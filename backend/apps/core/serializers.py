from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import (
    AuditLog,
    Company,
    CustomerProductPrice,
    FiscalYear,
    Partner,
    Period,
    Product,
    ProductPrice,
    Region,
    TaxCode,
    UnitOfMeasure,
)

User = get_user_model()


def default_company():
    return Company.objects.first()


class CompanyDefaultSerializer(serializers.ModelSerializer):
    """Base: `company` opsional saat input, default ke perusahaan pertama (single-company)."""

    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = [
            "id", "username", "first_name", "last_name", "email",
            "role", "phone", "is_active", "password",
        ]

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = User(**validated_data)
        user.set_password(password or User.objects.make_random_password())
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class MeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "role", "phone", "totp_enabled"]
        read_only_fields = fields


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = "__all__"


class FiscalYearSerializer(serializers.ModelSerializer):
    class Meta:
        model = FiscalYear
        fields = "__all__"


class PeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = Period
        fields = "__all__"


class RegionSerializer(serializers.ModelSerializer):
    label = serializers.SerializerMethodField()

    class Meta:
        model = Region
        fields = ["id", "code", "name", "province_code", "province_name", "label"]

    def get_label(self, obj):
        return f"{obj.name} — {obj.province_name}"


class PartnerSerializer(CompanyDefaultSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)
    province_name = serializers.CharField(source="city.province_name", read_only=True)

    class Meta:
        model = Partner
        fields = "__all__"

    def validate_price_level(self, value):
        if value in (None, ""):
            return 1
        if int(value) < 1 or int(value) > 5:
            raise serializers.ValidationError("Level harga harus di antara 1–5.")
        return value


class UnitOfMeasureSerializer(CompanyDefaultSerializer):
    class Meta:
        model = UnitOfMeasure
        fields = "__all__"


class ProductSerializer(CompanyDefaultSerializer):
    uom_name = serializers.CharField(source="uom.name", read_only=True)

    class Meta:
        model = Product
        fields = "__all__"


class TaxCodeSerializer(CompanyDefaultSerializer):
    class Meta:
        model = TaxCode
        fields = "__all__"


class ProductPriceSerializer(CompanyDefaultSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = ProductPrice
        fields = "__all__"


class CustomerProductPriceSerializer(CompanyDefaultSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    partner_name = serializers.CharField(source="partner.name", read_only=True)

    class Meta:
        model = CustomerProductPrice
        fields = "__all__"


class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = ["id", "user", "user_name", "action", "model_name", "object_id", "changes", "created_at"]

    def get_user_name(self, obj):
        return obj.user.get_username() if obj.user else "—"
