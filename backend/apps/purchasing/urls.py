from django.urls import path
from rest_framework.routers import DefaultRouter

from . import reports
from .views import (
    PurchaseOrderViewSet,
    VendorBillLineViewSet,
    VendorBillViewSet,
    VendorComplianceView,
    VendorDocumentViewSet,
    VendorPaymentViewSet,
)

router = DefaultRouter()
router.register("purchase-orders", PurchaseOrderViewSet)
router.register("vendor-bills", VendorBillViewSet)
router.register("bill-lines", VendorBillLineViewSet)
router.register("vendor-payments", VendorPaymentViewSet)
router.register("vendor-documents", VendorDocumentViewSet)

urlpatterns = router.urls + [
    path("reports/ap-aging/", reports.APAgingView.as_view()),
    path("reports/vendor-compliance/", VendorComplianceView.as_view({"get": "list"})),
    path("reports/periodic/", reports.PurchasePeriodicView.as_view()),
    path("reports/conversion/", reports.PurchaseConversionView.as_view()),
]
