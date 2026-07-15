from django.db import transaction
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import AuditLogMixin

from .models import FuelLog, MaintenanceRecord, Vehicle, VehicleDocument
from .serializers import (
    FuelLogSerializer,
    MaintenanceRecordSerializer,
    VehicleDocumentSerializer,
    VehicleSerializer,
)
from .services import post_maintenance


class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.select_related("assigned_driver").prefetch_related("documents").all()
    serializer_class = VehicleSerializer
    search_fields = ["code", "plate_number", "brand", "model"]
    filterset_fields = ["company", "status", "vehicle_type", "assigned_driver"]


class VehicleDocumentViewSet(viewsets.ModelViewSet):
    queryset = VehicleDocument.objects.select_related("vehicle").all()
    serializer_class = VehicleDocumentSerializer
    search_fields = ["number"]
    filterset_fields = ["vehicle", "doc_type"]


class MaintenanceRecordViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = MaintenanceRecord.objects.select_related("vehicle", "vendor", "journal_entry").all()
    serializer_class = MaintenanceRecordSerializer
    search_fields = ["description"]
    filterset_fields = ["company", "vehicle", "vendor"]

    @action(detail=True, methods=["post"], url_path="post")
    @transaction.atomic
    def post_doc(self, request, pk=None):
        rec = self.get_object()
        if rec.journal_entry_id:
            return Response({"detail": "Servis ini sudah diposting ke jurnal."}, status=400)
        if rec.cost <= 0:
            return Response({"detail": "Biaya harus lebih dari nol."}, status=400)
        try:
            entry = post_maintenance(rec)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        rec.journal_entry = entry
        rec.save(update_fields=["journal_entry"])
        self._audit("post", rec, {"cost": str(rec.cost)})
        return Response(self.get_serializer(rec).data)


class FuelLogViewSet(viewsets.ModelViewSet):
    queryset = FuelLog.objects.select_related("vehicle").all()
    serializer_class = FuelLogSerializer
    search_fields = ["vehicle__plate_number"]
    filterset_fields = ["vehicle"]
