from django.urls import path
from rest_framework.routers import DefaultRouter

from . import reports
from .views import (
    FuelLogViewSet,
    MaintenanceRecordViewSet,
    VehicleDocumentViewSet,
    VehicleViewSet,
)

router = DefaultRouter()
router.register("vehicles", VehicleViewSet)
router.register("vehicle-documents", VehicleDocumentViewSet)
router.register("maintenance-records", MaintenanceRecordViewSet)
router.register("fuel-logs", FuelLogViewSet)

urlpatterns = router.urls + [
    path("reports/document-expiry/", reports.DocumentExpiryView.as_view()),
    path("reports/vehicle-costs/", reports.VehicleCostView.as_view()),
]
