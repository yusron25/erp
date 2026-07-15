from decimal import Decimal

from rest_framework import serializers

from apps.core.models import Company
from apps.invoicing.models import SalesInvoice

from .models import (
    PurchaseReturn,
    PurchaseReturnLine,
    SalesReturn,
    SalesReturnLine,
)


def default_company():
    return Company.objects.first()


class SalesReturnLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True)

    class Meta:
        model = SalesReturnLine
        fields = [
            "id", "product", "product_name", "batch", "batch_number", "description",
            "quantity", "unit_price", "tax_code", "line_total",
        ]
        read_only_fields = ["line_total"]


class PurchaseReturnLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True)

    class Meta:
        model = PurchaseReturnLine
        fields = [
            "id", "product", "product_name", "batch", "batch_number", "description",
            "quantity", "unit_price", "tax_code", "line_total",
        ]
        read_only_fields = ["line_total"]


class _ReturnBase(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)
    partner_name = serializers.CharField(source="partner.name", read_only=True)

    line_model = None
    line_fk = None

    def _doc_company(self, attrs):
        return attrs.get("company") or (self.instance.company if self.instance else default_company())

    def validate(self, attrs):
        # Batch tiap baris (bila dipilih) harus milik produk & perusahaan yang sama.
        company = self._doc_company(attrs)
        lines = attrs.get("lines")
        if lines is not None:
            for ld in lines:
                batch = ld.get("batch")
                product = ld.get("product")
                if batch is None:
                    continue
                if product is not None and batch.product_id != product.id:
                    raise serializers.ValidationError(
                        {"lines": f"Batch '{batch.batch_number}' bukan milik produk {product}."}
                    )
                if company is not None and batch.company_id != company.id:
                    raise serializers.ValidationError({"lines": "Batch bukan milik perusahaan ini."})
        return attrs

    def _save_lines(self, doc, lines_data):
        for ld in lines_data:
            qty = Decimal(str(ld.get("quantity") or 0))
            price = Decimal(str(ld.get("unit_price") or 0))
            ld["line_total"] = qty * price
            self.line_model.objects.create(**{self.line_fk: doc, **ld})

    def create(self, validated_data):
        lines = validated_data.pop("lines", [])
        # Pin ke perusahaan aktif (single-company) — jangan percaya company dari klien.
        validated_data["company"] = default_company()
        doc = self.Meta.model.objects.create(**validated_data)
        self._save_lines(doc, lines)
        self._recompute(doc)
        return doc

    def update(self, instance, validated_data):
        if instance.status != self.Meta.model.Status.DRAFT:
            raise serializers.ValidationError("Retur terposting tidak dapat diubah.")
        lines = validated_data.pop("lines", None)
        validated_data.pop("company", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if lines is not None:
            instance.lines.all().delete()
            self._save_lines(instance, lines)
        self._recompute(instance)
        return instance


class SalesReturnSerializer(_ReturnBase):
    lines = SalesReturnLineSerializer(many=True)
    invoice_number = serializers.CharField(source="invoice.number", read_only=True)
    line_model = SalesReturnLine
    line_fk = "sales_return"

    class Meta:
        model = SalesReturn
        fields = "__all__"
        read_only_fields = ["subtotal", "tax_total", "total", "status", "number", "journal_entry"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        invoice = attrs.get("invoice") or (self.instance.invoice if self.instance else None)
        partner = attrs.get("partner") or (self.instance.partner if self.instance else None)
        company = self._doc_company(attrs)
        if invoice is not None:
            if invoice.status not in (SalesInvoice.Status.POSTED, SalesInvoice.Status.PAID):
                raise serializers.ValidationError(
                    {"invoice": "Faktur asal harus sudah diposting/lunas untuk dapat diretur."}
                )
            if partner is not None and invoice.partner_id != partner.id:
                raise serializers.ValidationError({"partner": "Pelanggan harus sama dengan faktur asal."})
            if company is not None and invoice.company_id != company.id:
                raise serializers.ValidationError({"invoice": "Faktur bukan milik perusahaan ini."})
        return attrs

    def _recompute(self, doc):
        from .services import recompute_sales_return_totals

        recompute_sales_return_totals(doc)


class PurchaseReturnSerializer(_ReturnBase):
    lines = PurchaseReturnLineSerializer(many=True)
    line_model = PurchaseReturnLine
    line_fk = "purchase_return"

    class Meta:
        model = PurchaseReturn
        fields = "__all__"
        read_only_fields = ["subtotal", "tax_total", "total", "status", "number", "journal_entry"]

    def _recompute(self, doc):
        from .services import recompute_purchase_return_totals

        recompute_purchase_return_totals(doc)
