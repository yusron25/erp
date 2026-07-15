from django.urls import path
from rest_framework.routers import DefaultRouter

from . import reports
from .views import (
    EfakturExportViewSet,
    FakturPajakViewSet,
    TaxPeriodViewSet,
    WithholdingTaxViewSet,
)

router = DefaultRouter()
router.register("faktur-pajak", FakturPajakViewSet)
router.register("withholding-taxes", WithholdingTaxViewSet)
router.register("tax-periods", TaxPeriodViewSet)
router.register("efaktur-exports", EfakturExportViewSet)

urlpatterns = router.urls + [
    path("reports/ppn-recap/", reports.PPNRecapView.as_view()),
    path("reports/pph-recap/", reports.PPhRecapView.as_view()),
    path("efaktur/export-csv/", reports.EfakturCSVView.as_view()),
]
