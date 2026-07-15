from decimal import Decimal

from rest_framework import serializers

from apps.core.models import Company

from .models import EfakturExport, FakturPajak, TaxPeriod, WithholdingTax


def default_company():
    return Company.objects.first()


class FakturPajakSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    source_number = serializers.SerializerMethodField()
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = FakturPajak
        fields = "__all__"
        read_only_fields = ["sales_invoice", "vendor_bill"]  # ditautkan saat generate

    def get_source_number(self, obj):
        if obj.sales_invoice_id:
            return obj.sales_invoice.number
        if obj.vendor_bill_id:
            return obj.vendor_bill.number
        return None

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class WithholdingTaxSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source="partner.name", read_only=True)
    pph_type_display = serializers.CharField(source="get_pph_type_display", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = WithholdingTax
        fields = "__all__"
        read_only_fields = ["amount"]

    @staticmethod
    def _amount(base, rate):
        return (Decimal(str(base or 0)) * Decimal(str(rate or 0)) / Decimal("100")).quantize(Decimal("0.01"))

    def create(self, validated_data):
        from .services import next_bukti_potong_number

        validated_data.setdefault("company", default_company())
        validated_data["amount"] = self._amount(validated_data.get("base_amount"), validated_data.get("rate"))
        obj = super().create(validated_data)
        if not obj.bukti_potong_number:
            obj.bukti_potong_number = next_bukti_potong_number(obj.company, obj.date)
            obj.save(update_fields=["bukti_potong_number"])
        return obj

    def update(self, instance, validated_data):
        validated_data.pop("company", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.amount = self._amount(instance.base_amount, instance.rate)
        instance.save()
        return instance


class TaxPeriodSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = TaxPeriod
        fields = "__all__"

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class EfakturExportSerializer(serializers.ModelSerializer):
    class Meta:
        model = EfakturExport
        fields = "__all__"
