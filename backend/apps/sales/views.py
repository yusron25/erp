from django.db import transaction
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import AuditLogMixin

from .models import SalesOrder
from .serializers import SalesOrderSerializer
from .services import create_invoice_from_order, next_so_number, recompute_order_totals


class SalesOrderViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = SalesOrder.objects.select_related("partner", "invoice").prefetch_related(
        "lines", "lines__product", "lines__tax_code"
    ).all()
    serializer_class = SalesOrderSerializer
    search_fields = ["number", "notes", "partner__name"]
    filterset_fields = ["company", "partner", "status"]

    def destroy(self, request, *args, **kwargs):
        order = self.get_object()
        if order.status != SalesOrder.Status.DRAFT:
            return Response({"detail": "Hanya sales order draft yang dapat dihapus."}, status=400)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def confirm(self, request, pk=None):
        order = self.get_object()
        if order.status != SalesOrder.Status.DRAFT:
            return Response({"detail": "Hanya order draft yang dapat dikonfirmasi."}, status=400)
        if not order.lines.exists():
            return Response({"detail": "Sales order belum memiliki baris."}, status=400)
        recompute_order_totals(order)
        if not order.number:
            order.number = next_so_number(order)
        order.status = SalesOrder.Status.CONFIRMED
        order.save()
        self._audit("confirm", order, {"number": order.number})
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=["post"], url_path="make-invoice")
    @transaction.atomic
    def make_invoice(self, request, pk=None):
        order = self.get_object()
        if order.status != SalesOrder.Status.CONFIRMED:
            return Response({"detail": "Hanya order terkonfirmasi yang dapat difakturkan."}, status=400)
        from apps.invoicing.credit import ensure_customer_can_transact
        ensure_customer_can_transact(order.partner, order.total)
        invoice = create_invoice_from_order(order)
        order.invoice = invoice
        order.status = SalesOrder.Status.INVOICED
        order.save()
        self._audit("make_invoice", order, {"invoice_id": invoice.pk})
        data = self.get_serializer(order).data
        data["created_invoice_id"] = invoice.pk
        return Response(data)
