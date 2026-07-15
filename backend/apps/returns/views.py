from django.db import transaction
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import AuditLogMixin

from .models import PurchaseReturn, SalesReturn
from .serializers import PurchaseReturnSerializer, SalesReturnSerializer
from .services import (
    build_purchase_return_from_sales_return,
    next_purchase_return_number,
    next_sales_return_number,
    post_purchase_return,
    post_sales_return,
)


class SalesReturnViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = SalesReturn.objects.select_related("partner", "invoice", "warehouse").prefetch_related(
        "lines", "lines__product", "lines__batch"
    ).all()
    serializer_class = SalesReturnSerializer
    search_fields = ["number", "notes", "partner__name", "invoice__number"]
    filterset_fields = ["company", "partner", "invoice", "status", "reason"]

    def destroy(self, request, *args, **kwargs):
        ret = self.get_object()
        if ret.status != SalesReturn.Status.DRAFT:
            return Response({"detail": "Hanya retur draft yang dapat dihapus."}, status=400)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="post")
    @transaction.atomic
    def post_doc(self, request, pk=None):
        ret = self.get_object()
        if ret.status != SalesReturn.Status.DRAFT:
            return Response({"detail": "Hanya retur draft yang dapat diposting."}, status=400)
        if not ret.lines.exists():
            return Response({"detail": "Retur belum memiliki baris."}, status=400)
        if ret.total <= 0:
            return Response({"detail": "Total retur harus lebih dari nol."}, status=400)
        if not ret.number:
            ret.number = next_sales_return_number(ret)
        try:
            entry = post_sales_return(ret)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        ret.journal_entry = entry
        ret.status = SalesReturn.Status.POSTED
        ret.save()
        self._audit("post", ret, {"number": ret.number, "total": str(ret.total)})
        from apps.notifications.dispatcher import dispatch
        dispatch("sales_return_posted", f"Retur penjualan {ret.number}",
                 f"{ret.partner.name} — total {ret.total} ({ret.get_reason_display()})", company=ret.company)
        return Response(self.get_serializer(ret).data)

    @action(detail=True, methods=["post"], url_path="to-supplier")
    @transaction.atomic
    def to_supplier(self, request, pk=None):
        """Buat draft retur pembelian (ke pemasok) dari retur penjualan ini, per batch."""
        ret = self.get_object()
        if ret.status != SalesReturn.Status.POSTED:
            return Response({"detail": "Retur penjualan harus diposting dulu."}, status=400)
        if ret.purchase_returns.exists():
            return Response(
                {"detail": "Retur pembelian sudah pernah dibuat dari retur penjualan ini."},
                status=400,
            )
        created = build_purchase_return_from_sales_return(ret)
        if not created:
            return Response(
                {"detail": "Tidak ada batch dengan info pemasok pada retur ini — tak dapat dibuat retur pembelian otomatis."},
                status=400,
            )
        self._audit("to_supplier", ret, {"purchase_returns": [p.number or p.pk for p in created]})
        return Response({
            "created": [{"id": p.id, "partner": p.partner.name, "total": str(p.total)} for p in created]
        })


class PurchaseReturnViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = PurchaseReturn.objects.select_related("partner", "warehouse", "source_sales_return").prefetch_related(
        "lines", "lines__product", "lines__batch"
    ).all()
    serializer_class = PurchaseReturnSerializer
    search_fields = ["number", "notes", "partner__name"]
    filterset_fields = ["company", "partner", "status", "reason"]

    def destroy(self, request, *args, **kwargs):
        ret = self.get_object()
        if ret.status != PurchaseReturn.Status.DRAFT:
            return Response({"detail": "Hanya retur draft yang dapat dihapus."}, status=400)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="post")
    @transaction.atomic
    def post_doc(self, request, pk=None):
        ret = self.get_object()
        if ret.status != PurchaseReturn.Status.DRAFT:
            return Response({"detail": "Hanya retur draft yang dapat diposting."}, status=400)
        if not ret.lines.exists():
            return Response({"detail": "Retur belum memiliki baris."}, status=400)
        if ret.total <= 0:
            return Response({"detail": "Total retur harus lebih dari nol."}, status=400)
        if not ret.number:
            ret.number = next_purchase_return_number(ret)
        try:
            entry = post_purchase_return(ret)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        ret.journal_entry = entry
        ret.status = PurchaseReturn.Status.POSTED
        ret.save()
        self._audit("post", ret, {"number": ret.number, "total": str(ret.total)})
        from apps.notifications.dispatcher import dispatch
        dispatch("purchase_return_posted", f"Retur pembelian {ret.number}",
                 f"{ret.partner.name} — total {ret.total} ({ret.get_reason_display()})", company=ret.company)
        return Response(self.get_serializer(ret).data)
