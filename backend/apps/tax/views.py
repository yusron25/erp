from django.http import HttpResponse
from django.utils.dateparse import parse_date
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import AuditLogMixin
from apps.core.models import Company

from .pdf import bukti_potong_pdf

from .models import EfakturExport, FakturPajak, TaxPeriod, WithholdingTax
from .serializers import (
    EfakturExportSerializer,
    FakturPajakSerializer,
    TaxPeriodSerializer,
    WithholdingTaxSerializer,
)
from .services import generate_faktur_pajak


class FakturPajakViewSet(viewsets.ModelViewSet):
    queryset = FakturPajak.objects.select_related("partner", "sales_invoice", "vendor_bill").all()
    serializer_class = FakturPajakSerializer
    search_fields = ["faktur_number", "npwp", "partner__name"]
    filterset_fields = ["company", "nature", "partner", "status"]
    write_roles = {"admin", "accountant"}

    @action(detail=False, methods=["post"])
    def generate(self, request):
        """Generate Faktur Pajak dari faktur/tagihan terposting."""
        company = Company.objects.first()
        nature = request.data.get("nature", "output")
        date_from = parse_date(request.data.get("date_from") or "")
        date_to = parse_date(request.data.get("date_to") or "")
        created = generate_faktur_pajak(company, nature, date_from, date_to)
        return Response({"created": len(created), "nature": nature})


class WithholdingTaxViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = WithholdingTax.objects.select_related("partner").all()
    serializer_class = WithholdingTaxSerializer
    search_fields = ["bukti_potong_number", "partner__name"]
    filterset_fields = ["company", "pph_type", "partner"]
    write_roles = {"admin", "accountant"}

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        wht = self.get_object()
        resp = HttpResponse(bukti_potong_pdf(wht), content_type="application/pdf")
        fname = (wht.bukti_potong_number or f"bukti-potong-{wht.pk}").replace("/", "-")
        resp["Content-Disposition"] = f'inline; filename="{fname}.pdf"'
        return resp


class TaxPeriodViewSet(viewsets.ModelViewSet):
    queryset = TaxPeriod.objects.all()
    serializer_class = TaxPeriodSerializer
    search_fields = ["name"]
    filterset_fields = ["company", "month", "year", "is_reported"]
    write_roles = {"admin", "accountant"}


class EfakturExportViewSet(viewsets.ModelViewSet):
    queryset = EfakturExport.objects.all()
    serializer_class = EfakturExportSerializer
    search_fields = ["period", "note"]
    filterset_fields = ["company", "period"]
    write_roles = {"admin", "accountant"}
