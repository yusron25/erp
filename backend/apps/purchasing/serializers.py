from decimal import Decimal

from rest_framework import serializers

from apps.core.models import Company

from .models import PurchaseOrder, VendorBill, VendorBillLine, VendorDocument, VendorPayment


def default_company():
    return Company.objects.first()


class PurchaseOrderSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = PurchaseOrder
        fields = "__all__"

    def create(self, validated_data):
        from .compliance import ensure_vendor_compliant

        validated_data.setdefault("company", default_company())
        ensure_vendor_compliant(validated_data.get("partner"))
        return super().create(validated_data)

    def update(self, instance, validated_data):
        from .compliance import ensure_vendor_compliant

        ensure_vendor_compliant(validated_data.get("partner") or instance.partner)
        return super().update(instance, validated_data)


class VendorDocumentSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = VendorDocument
        fields = "__all__"

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class VendorBillLineSerializer(serializers.ModelSerializer):
    product_name = serializers.SerializerMethodField()
    tax_rate = serializers.SerializerMethodField()
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True)

    class Meta:
        model = VendorBillLine
        fields = [
            "id", "product", "product_name", "batch", "batch_number", "description",
            "quantity", "unit_price", "tax_code", "tax_rate", "line_total",
        ]
        read_only_fields = ["line_total", "batch"]

    def get_product_name(self, obj):
        return obj.product.name if obj.product else None

    def get_tax_rate(self, obj):
        return obj.tax_code.rate if obj.tax_code else None


class VendorBillSerializer(serializers.ModelSerializer):
    lines = VendorBillLineSerializer(many=True)
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = VendorBill
        fields = "__all__"
        read_only_fields = ["subtotal", "tax_total", "total", "journal_entry", "status", "number"]

    def _save_lines(self, bill, lines_data):
        for ld in lines_data:
            qty = Decimal(str(ld.get("quantity") or 0))
            price = Decimal(str(ld.get("unit_price") or 0))
            ld["line_total"] = qty * price
            VendorBillLine.objects.create(bill=bill, **ld)

    def create(self, validated_data):
        from .compliance import ensure_vendor_compliant
        from .services import recompute_bill_totals

        lines = validated_data.pop("lines", [])
        validated_data.setdefault("company", default_company())
        ensure_vendor_compliant(validated_data.get("partner"))
        bill = VendorBill.objects.create(**validated_data)
        self._save_lines(bill, lines)
        recompute_bill_totals(bill)
        return bill

    def update(self, instance, validated_data):
        from .compliance import ensure_vendor_compliant
        from .services import recompute_bill_totals

        if instance.status != VendorBill.Status.DRAFT:
            raise serializers.ValidationError("Tagihan terposting tidak dapat diubah.")
        ensure_vendor_compliant(validated_data.get("partner") or instance.partner)
        lines = validated_data.pop("lines", None)
        validated_data.pop("company", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if lines is not None:
            instance.lines.all().delete()
            self._save_lines(instance, lines)
        recompute_bill_totals(instance)
        return instance


class VendorPaymentSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = VendorPayment
        fields = "__all__"
        read_only_fields = ["journal_entry"]  # ditautkan server saat posting

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)
