from django.contrib.auth import get_user_model
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .mixins import AuditLogMixin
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
from .serializers import (
    AuditLogSerializer,
    CompanySerializer,
    CustomerProductPriceSerializer,
    FiscalYearSerializer,
    MeSerializer,
    PartnerSerializer,
    PeriodSerializer,
    ProductSerializer,
    ProductPriceSerializer,
    RegionSerializer,
    TaxCodeSerializer,
    UnitOfMeasureSerializer,
    UserSerializer,
)

User = get_user_model()


class MeView(APIView):
    """Profil user yang sedang login."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(MeSerializer(request.user).data)


class UserViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("username")
    serializer_class = UserSerializer
    search_fields = ["username", "first_name", "last_name", "email"]
    filterset_fields = ["role", "is_active"]
    # Manajemen user: admin saja (baca & tulis).
    read_roles = {User.Role.ADMIN}
    write_roles = {User.Role.ADMIN}


class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    search_fields = ["name", "npwp"]
    write_roles = {User.Role.ADMIN}  # pengaturan perusahaan: admin


class FiscalYearViewSet(viewsets.ModelViewSet):
    queryset = FiscalYear.objects.all()
    serializer_class = FiscalYearSerializer
    filterset_fields = ["company", "is_closed"]
    write_roles = {User.Role.ADMIN, User.Role.ACCOUNTANT}


class PeriodViewSet(viewsets.ModelViewSet):
    queryset = Period.objects.all()
    serializer_class = PeriodSerializer
    filterset_fields = ["fiscal_year", "is_closed"]
    write_roles = {User.Role.ADMIN, User.Role.ACCOUNTANT}


class PartnerViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = Partner.objects.all()
    serializer_class = PartnerSerializer
    search_fields = ["name", "code", "npwp", "email"]
    filterset_fields = ["kind", "is_active", "company"]


class UnitOfMeasureViewSet(viewsets.ModelViewSet):
    queryset = UnitOfMeasure.objects.all()
    serializer_class = UnitOfMeasureSerializer
    search_fields = ["name", "code"]
    filterset_fields = ["company"]


class ProductViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = Product.objects.select_related("uom").all()
    serializer_class = ProductSerializer
    search_fields = ["name", "code"]
    filterset_fields = ["kind", "is_active", "company"]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user").all()
    serializer_class = AuditLogSerializer
    search_fields = ["model_name", "action", "object_id"]
    filterset_fields = ["action", "model_name", "user"]
    read_roles = {User.Role.ADMIN, User.Role.ACCOUNTANT}  # log audit: sensitif


class TaxCodeViewSet(viewsets.ModelViewSet):
    queryset = TaxCode.objects.all()
    serializer_class = TaxCodeSerializer
    search_fields = ["code", "name"]
    filterset_fields = ["tax_type", "nature", "is_active", "company"]


class RegionViewSet(viewsets.ReadOnlyModelViewSet):
    """Master Kota/Kabupaten BPOM (read-only) — untuk pilih lokasi mitra."""

    queryset = Region.objects.all()
    serializer_class = RegionSerializer
    search_fields = ["name", "province_name", "code"]
    filterset_fields = ["province_code"]


class ProductPriceViewSet(viewsets.ModelViewSet):
    queryset = ProductPrice.objects.select_related("product").all()
    serializer_class = ProductPriceSerializer
    search_fields = ["product__name", "product__code"]
    filterset_fields = ["product", "level", "company"]


class CustomerProductPriceViewSet(viewsets.ModelViewSet):
    queryset = CustomerProductPrice.objects.select_related("product", "partner").all()
    serializer_class = CustomerProductPriceSerializer
    search_fields = ["product__name", "partner__name"]
    filterset_fields = ["partner", "product", "company"]


class PriceBookView(APIView):
    """Snapshot daftar harga untuk frontend: harga per level tiap produk."""

    def get(self, request):
        from .pricing import price_book

        company = Company.objects.first()
        return Response({"book": price_book(company) if company else {}})
