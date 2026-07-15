from django.db import transaction
from django.utils.dateparse import parse_date
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import AuditLogMixin
from apps.core.models import Partner

from .compliance import ensure_vendor_compliant, vendor_compliance
from .models import PurchaseOrder, VendorBill, VendorBillLine, VendorDocument, VendorPayment
from .serializers import (
    PurchaseOrderSerializer,
    VendorBillLineSerializer,
    VendorBillSerializer,
    VendorDocumentSerializer,
    VendorPaymentSerializer,
)
from .services import (
    next_bill_number,
    post_vendor_bill,
    post_vendor_payment,
    recompute_bill_totals,
)


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related("partner").all()
    serializer_class = PurchaseOrderSerializer
    search_fields = ["number", "notes", "partner__name"]
    filterset_fields = ["company", "partner", "status"]


class VendorBillViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = VendorBill.objects.select_related("partner").prefetch_related(
        "lines", "lines__product", "lines__tax_code"
    ).all()
    serializer_class = VendorBillSerializer
    search_fields = ["number", "notes", "partner__name"]
    filterset_fields = ["company", "partner", "status"]

    def destroy(self, request, *args, **kwargs):
        bill = self.get_object()
        if bill.status != VendorBill.Status.DRAFT:
            return Response({"detail": "Hanya tagihan draft yang dapat dihapus."}, status=400)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="post")
    @transaction.atomic
    def post_doc(self, request, pk=None):
        # Kunci baris agar posting ganda (double-click) tak menggandakan jurnal/batch/mutasi.
        bill = VendorBill.objects.select_for_update().get(pk=self.get_object().pk)
        if bill.status != VendorBill.Status.DRAFT:
            return Response({"detail": "Hanya tagihan draft yang dapat diposting."}, status=400)
        if not bill.lines.exists():
            return Response({"detail": "Tagihan belum memiliki baris."}, status=400)
        recompute_bill_totals(bill)
        if bill.total <= 0:
            return Response({"detail": "Total tagihan harus lebih dari nol."}, status=400)
        ensure_vendor_compliant(bill.partner)
        if not bill.number:
            bill.number = next_bill_number(bill)
        try:
            entry = post_vendor_bill(bill)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        bill.journal_entry = entry
        bill.status = VendorBill.Status.POSTED
        bill.save()
        from apps.inventory.services import record_stock_for_lines
        record_stock_for_lines(bill.company, bill.date, "in", bill.lines.all(), reference=bill.number, partner=bill.partner)
        self._audit("post", bill, {"number": bill.number, "total": str(bill.total)})
        from apps.notifications.dispatcher import dispatch
        dispatch("vendor_bill_posted", f"Tagihan {bill.number} diposting",
                 f"{bill.partner.name} — total {bill.total}", company=bill.company)
        return Response(self.get_serializer(bill).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def pay(self, request, pk=None):
        bill = self.get_object()
        if bill.status != VendorBill.Status.POSTED:
            return Response({"detail": "Hanya tagihan terposting yang dapat dibayar."}, status=400)
        pay_date = parse_date(request.data.get("date") or "") or bill.date
        payment = VendorPayment.objects.create(
            company=bill.company,
            partner=bill.partner,
            date=pay_date,
            amount=bill.total,
            method=request.data.get("method", ""),
        )
        try:
            entry = post_vendor_payment(payment)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        payment.journal_entry = entry
        payment.save()
        bill.status = VendorBill.Status.PAID
        bill.save()
        self._audit("pay", bill, {"amount": str(payment.amount), "method": payment.method})
        return Response(self.get_serializer(bill).data)


class VendorBillLineViewSet(viewsets.ReadOnlyModelViewSet):
    # Read-only: baris dikelola lewat VendorBill (nested), menjaga kunci tagihan terposting.
    queryset = VendorBillLine.objects.all()
    serializer_class = VendorBillLineSerializer
    search_fields = ["description"]
    filterset_fields = ["bill", "product", "tax_code"]


class VendorPaymentViewSet(viewsets.ModelViewSet):
    queryset = VendorPayment.objects.select_related("partner").all()
    serializer_class = VendorPaymentSerializer
    search_fields = ["method", "partner__name"]
    filterset_fields = ["company", "partner", "method"]


class VendorDocumentViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = VendorDocument.objects.select_related("partner").all()
    serializer_class = VendorDocumentSerializer
    search_fields = ["number", "partner__name", "doc_type"]
    filterset_fields = ["company", "partner", "doc_type"]


class VendorComplianceView(viewsets.ViewSet):
    """Status kelayakan dokumen setiap pemasok — untuk memfilter pilihan di UI purchasing."""

    def list(self, request):
        vendors = Partner.objects.filter(kind__in=["vendor", "both"], is_active=True).prefetch_related("vendor_documents")
        rows = []
        for v in vendors:
            c = vendor_compliance(v)
            rows.append({"id": v.id, "name": v.name, "ok": c["compliant"],
                         "note": None if c["compliant"] else "; ".join(c["reasons"])})
        return Response({"rows": rows})
