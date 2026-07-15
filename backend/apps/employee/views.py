from django.db import transaction
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import AuditLogMixin

from .models import Department, Employee, EmployeeDocument, Position, Reimbursement
from .serializers import (
    DepartmentSerializer,
    EmployeeDocumentSerializer,
    EmployeeSerializer,
    PositionSerializer,
    ReimbursementSerializer,
)
from .services import post_reimbursement


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    search_fields = ["code", "name"]
    filterset_fields = ["company"]


class PositionViewSet(viewsets.ModelViewSet):
    queryset = Position.objects.select_related("department").all()
    serializer_class = PositionSerializer
    search_fields = ["title"]
    filterset_fields = ["company", "department"]


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related("department", "position").prefetch_related("documents").all()
    serializer_class = EmployeeSerializer
    search_fields = ["employee_number", "name", "nik", "npwp", "email"]
    filterset_fields = ["company", "department", "position", "status"]


class EmployeeDocumentViewSet(viewsets.ModelViewSet):
    queryset = EmployeeDocument.objects.select_related("employee").all()
    serializer_class = EmployeeDocumentSerializer
    search_fields = ["doc_type", "number"]
    filterset_fields = ["employee", "doc_type"]


class ReimbursementViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = Reimbursement.objects.select_related("employee", "journal_entry").all()
    serializer_class = ReimbursementSerializer
    search_fields = ["description", "employee__name"]
    filterset_fields = ["company", "employee", "status"]

    @action(detail=True, methods=["post"], url_path="post")
    @transaction.atomic
    def post_doc(self, request, pk=None):
        reimb = self.get_object()
        if reimb.journal_entry_id:
            return Response({"detail": "Reimbursement ini sudah diposting ke jurnal."}, status=400)
        if reimb.amount <= 0:
            return Response({"detail": "Jumlah harus lebih dari nol."}, status=400)
        try:
            entry = post_reimbursement(reimb)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        reimb.journal_entry = entry
        reimb.status = Reimbursement.Status.PAID
        reimb.save()
        self._audit("post", reimb, {"amount": str(reimb.amount)})
        return Response(self.get_serializer(reimb).data)
