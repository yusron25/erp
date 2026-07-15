from decimal import Decimal

from rest_framework import serializers

from apps.core.models import Company

from .models import CreditNote, CustomerPayment, InvoiceTemplate, SalesInvoice, SalesInvoiceLine


def default_company():
    return Company.objects.first()


class SalesInvoiceLineSerializer(serializers.ModelSerializer):
    product_name = serializers.SerializerMethodField()
    tax_rate = serializers.SerializerMethodField()
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True)

    class Meta:
        model = SalesInvoiceLine
        fields = [
            "id", "product", "product_name", "batch", "batch_number", "description",
            "quantity", "unit_price", "tax_code", "tax_rate", "line_total",
        ]
        read_only_fields = ["line_total"]

    def get_product_name(self, obj):
        return obj.product.name if obj.product else None

    def get_tax_rate(self, obj):
        return obj.tax_code.rate if obj.tax_code else None


class SalesInvoiceSerializer(serializers.ModelSerializer):
    lines = SalesInvoiceLineSerializer(many=True)
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = SalesInvoice
        fields = "__all__"
        read_only_fields = ["subtotal", "tax_total", "total", "journal_entry", "status", "number"]

    def validate(self, attrs):
        # Batch tiap baris (bila dipilih) harus milik produk & perusahaan yang sama.
        company = attrs.get("company") or (self.instance.company if self.instance else default_company())
        for ld in attrs.get("lines", []) or []:
            batch = ld.get("batch")
            product = ld.get("product")
            if batch is None:
                continue
            if product is not None and batch.product_id != product.id:
                raise serializers.ValidationError({"lines": f"Batch '{batch.batch_number}' bukan milik produk {product}."})
            if company is not None and batch.company_id != company.id:
                raise serializers.ValidationError({"lines": "Batch bukan milik perusahaan ini."})
        return attrs

    def _save_lines(self, invoice, lines_data):
        for ld in lines_data:
            qty = Decimal(str(ld.get("quantity") or 0))
            price = Decimal(str(ld.get("unit_price") or 0))
            ld["line_total"] = qty * price
            SalesInvoiceLine.objects.create(invoice=invoice, **ld)

    def create(self, validated_data):
        from .credit import ensure_customer_can_transact
        from .services import recompute_invoice_totals

        lines = validated_data.pop("lines", [])
        validated_data.setdefault("company", default_company())
        total = Decimal("0")
        for ld in lines:
            lt = Decimal(str(ld.get("quantity") or 0)) * Decimal(str(ld.get("unit_price") or 0))
            total += lt
            tc = ld.get("tax_code")
            if tc:
                total += (lt * tc.rate / Decimal("100")).quantize(Decimal("0.01"))
        ensure_customer_can_transact(validated_data.get("partner"), total)
        invoice = SalesInvoice.objects.create(**validated_data)
        self._save_lines(invoice, lines)
        recompute_invoice_totals(invoice)
        return invoice

    def update(self, instance, validated_data):
        from .services import recompute_invoice_totals

        if instance.status != SalesInvoice.Status.DRAFT:
            raise serializers.ValidationError("Faktur terposting tidak dapat diubah.")
        lines = validated_data.pop("lines", None)
        validated_data.pop("company", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if lines is not None:
            instance.lines.all().delete()
            self._save_lines(instance, lines)
        recompute_invoice_totals(instance)
        return instance


class CustomerPaymentSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = CustomerPayment
        fields = "__all__"
        read_only_fields = ["journal_entry"]  # ditautkan server saat posting

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class InvoiceTemplateSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = InvoiceTemplate
        fields = "__all__"

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class CreditNoteSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = CreditNote
        fields = "__all__"

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)
