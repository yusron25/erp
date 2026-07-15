"""Ringkasan KPI dashboard — agregasi lintas modul (dibaca dari data terposting)."""
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Company

ZERO = Decimal("0")
CASH_CODES = ["1-1110", "1-1120"]  # Kas, Bank


class DashboardSummaryView(APIView):
    def get(self, request):
        from apps.accounting.models import JournalLine
        from apps.fleet.models import VehicleDocument
        from apps.invoicing.models import SalesInvoice
        from apps.purchasing.models import VendorBill

        company = Company.objects.first()
        today = date.today()

        cash = JournalLine.objects.filter(
            entry__is_posted=True, entry__company=company, account__code__in=CASH_CODES
        ).aggregate(d=Sum("debit"), c=Sum("credit"))
        cash_balance = (cash["d"] or ZERO) - (cash["c"] or ZERO)

        ar = SalesInvoice.objects.filter(company=company, status=SalesInvoice.Status.POSTED).aggregate(s=Sum("total"))["s"] or ZERO
        ap = VendorBill.objects.filter(company=company, status=VendorBill.Status.POSTED).aggregate(s=Sum("total"))["s"] or ZERO

        overdue = SalesInvoice.objects.filter(
            company=company, status=SalesInvoice.Status.POSTED, due_date__lt=today
        ).count()

        fleet_docs = VehicleDocument.objects.filter(
            vehicle__company=company, expiry_date__isnull=False, expiry_date__lte=today + timedelta(days=60)
        ).count()

        ppn_out = SalesInvoice.objects.filter(
            company=company, status__in=["posted", "paid"], date__year=today.year, date__month=today.month
        ).aggregate(s=Sum("tax_total"))["s"] or ZERO
        ppn_in = VendorBill.objects.filter(
            company=company, status__in=["posted", "paid"], date__year=today.year, date__month=today.month
        ).aggregate(s=Sum("tax_total"))["s"] or ZERO

        return Response({
            "as_of": today,
            "cash_balance": cash_balance,
            "ar_total": ar,
            "ap_total": ap,
            "overdue_invoices": overdue,
            "fleet_docs_expiring": fleet_docs,
            "ppn_month": ppn_out - ppn_in,
        })
