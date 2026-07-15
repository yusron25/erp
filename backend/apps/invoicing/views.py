from django.db import transaction
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import AuditLogMixin

from .credit import ensure_customer_can_transact
from .pdf import sales_invoice_pdf

from .models import CreditNote, CustomerPayment, InvoiceTemplate, SalesInvoice, SalesInvoiceLine
from .serializers import (
    CreditNoteSerializer,
    CustomerPaymentSerializer,
    InvoiceTemplateSerializer,
    SalesInvoiceLineSerializer,
    SalesInvoiceSerializer,
)
from .services import (
    next_invoice_number,
    post_customer_payment,
    post_sales_invoice,
    recompute_invoice_totals,
)


class SalesInvoiceViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = SalesInvoice.objects.select_related("partner").prefetch_related(
        "lines", "lines__product", "lines__tax_code"
    ).all()
    serializer_class = SalesInvoiceSerializer
    search_fields = ["number", "notes", "partner__name"]
    filterset_fields = ["company", "partner", "status", "currency"]

    def destroy(self, request, *args, **kwargs):
        invoice = self.get_object()
        if invoice.status != SalesInvoice.Status.DRAFT:
            return Response({"detail": "Hanya faktur draft yang dapat dihapus."}, status=400)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="post")
    @transaction.atomic
    def post_doc(self, request, pk=None):
        # Kunci baris agar posting ganda (double-click) tak menggandakan jurnal/mutasi.
        invoice = SalesInvoice.objects.select_for_update().get(pk=self.get_object().pk)
        if invoice.status != SalesInvoice.Status.DRAFT:
            return Response({"detail": "Hanya faktur draft yang dapat diposting."}, status=400)
        if not invoice.lines.exists():
            return Response({"detail": "Faktur belum memiliki baris."}, status=400)
        recompute_invoice_totals(invoice)
        if invoice.total <= 0:
            return Response({"detail": "Total faktur harus lebih dari nol."}, status=400)
        ensure_customer_can_transact(invoice.partner, invoice.total)
        from apps.inventory.services import validate_sales_dispatch
        dispatch_err = validate_sales_dispatch(invoice.lines.all())
        if dispatch_err:
            return Response({"detail": dispatch_err}, status=400)
        if not invoice.number:
            invoice.number = next_invoice_number(invoice)
        try:
            entry = post_sales_invoice(invoice)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        invoice.journal_entry = entry
        invoice.status = SalesInvoice.Status.POSTED
        invoice.save()
        from apps.inventory.services import record_stock_for_lines
        record_stock_for_lines(invoice.company, invoice.date, "out", invoice.lines.all(), reference=invoice.number)
        self._audit("post", invoice, {"number": invoice.number, "total": str(invoice.total)})
        from apps.notifications.dispatcher import dispatch
        dispatch("sales_invoice_posted", f"Faktur {invoice.number} diposting",
                 f"{invoice.partner.name} — total {invoice.total}", company=invoice.company)
        return Response(self.get_serializer(invoice).data)

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        invoice = self.get_object()
        resp = HttpResponse(sales_invoice_pdf(invoice), content_type="application/pdf")
        fname = (invoice.number or f"faktur-{invoice.pk}").replace("/", "-")
        resp["Content-Disposition"] = f'inline; filename="{fname}.pdf"'
        return resp

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def pay(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status != SalesInvoice.Status.POSTED:
            return Response({"detail": "Hanya faktur terposting yang dapat dibayar."}, status=400)
        pay_date = parse_date(request.data.get("date") or "") or invoice.date
        payment = CustomerPayment.objects.create(
            company=invoice.company,
            partner=invoice.partner,
            date=pay_date,
            amount=invoice.total,
            method=request.data.get("method", ""),
            reference=invoice.number,
        )
        try:
            entry = post_customer_payment(payment)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        payment.journal_entry = entry
        payment.save()
        invoice.status = SalesInvoice.Status.PAID
        invoice.save()
        self._audit("pay", invoice, {"amount": str(payment.amount), "method": payment.method})
        from apps.notifications.dispatcher import dispatch
        dispatch("customer_payment", f"Pembayaran faktur {invoice.number}",
                 f"{invoice.partner.name} membayar {payment.amount} ({payment.method})", company=invoice.company)
        return Response(self.get_serializer(invoice).data)


class SalesInvoiceLineViewSet(viewsets.ReadOnlyModelViewSet):
    # Read-only: baris dikelola lewat SalesInvoice (nested), menjaga kunci faktur terposting.
    queryset = SalesInvoiceLine.objects.all()
    serializer_class = SalesInvoiceLineSerializer
    search_fields = ["description"]
    filterset_fields = ["invoice", "product", "tax_code"]


class CustomerPaymentViewSet(viewsets.ModelViewSet):
    queryset = CustomerPayment.objects.select_related("partner").all()
    serializer_class = CustomerPaymentSerializer
    search_fields = ["reference", "method", "partner__name"]
    filterset_fields = ["company", "partner", "method"]


class CreditNoteViewSet(viewsets.ModelViewSet):
    queryset = CreditNote.objects.select_related("partner").all()
    serializer_class = CreditNoteSerializer
    search_fields = ["reason", "partner__name"]
    filterset_fields = ["company", "partner"]


class InvoiceTemplateViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = InvoiceTemplate.objects.all()
    serializer_class = InvoiceTemplateSerializer
    search_fields = ["name"]
    filterset_fields = ["company", "is_default"]

    @action(detail=True, methods=["get"])
    def preview(self, request, pk=None):
        """Pratinjau PDF template ini memakai faktur terbaru sebagai contoh."""
        tpl = self.get_object()
        invoice = (
            SalesInvoice.objects.filter(company=tpl.company).prefetch_related("lines", "lines__product").first()
        )
        if invoice is None:
            return Response({"detail": "Belum ada faktur untuk dijadikan contoh pratinjau."}, status=400)
        resp = HttpResponse(sales_invoice_pdf(invoice, tpl=tpl), content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="preview-template-{tpl.pk}.pdf"'
        return resp
