from datetime import date
from decimal import Decimal

from django.utils.dateparse import parse_date
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Company, Partner

from .credit import customer_status
from .models import SalesInvoice

ZERO = Decimal("0")
BUCKETS = ["current", "d1_30", "d31_60", "d61_90", "d90_plus"]


def _company_id(request):
    cid = request.query_params.get("company")
    if cid:
        return cid
    company = Company.objects.first()
    return company.id if company else None


def _bucket(days):
    if days <= 0:
        return "current"
    if days <= 30:
        return "d1_30"
    if days <= 60:
        return "d31_60"
    if days <= 90:
        return "d61_90"
    return "d90_plus"


class ARAgingView(APIView):
    """Umur piutang: faktur terposting (belum lunas), dikelompokkan per bucket umur."""

    def get(self, request):
        as_of = parse_date(request.query_params.get("as_of") or "") or date.today()
        invoices = (
            SalesInvoice.objects.filter(
                company_id=_company_id(request), status=SalesInvoice.Status.POSTED
            )
            .select_related("partner")
            .order_by("due_date", "date")
        )
        rows = []
        buckets = {b: ZERO for b in BUCKETS}
        total = ZERO
        for inv in invoices:
            due = inv.due_date or inv.date
            days = (as_of - due).days
            b = _bucket(days)
            rows.append({
                "id": inv.id,
                "number": inv.number,
                "partner": inv.partner.name,
                "date": inv.date,
                "due_date": inv.due_date,
                "days_overdue": max(days, 0),
                "total": inv.total,
                "bucket": b,
            })
            buckets[b] += inv.total
            total += inv.total
        return Response({"as_of": as_of, "rows": rows, "buckets": buckets, "total": total})


class CustomerCreditView(APIView):
    """Status kredit tiap pelanggan (untuk memfilter pilihan di UI penjualan)."""

    def get(self, request):
        customers = Partner.objects.filter(kind__in=["customer", "both"], is_active=True)
        rows = []
        for c in customers:
            st = customer_status(c)
            rows.append({
                "id": c.id, "name": c.name, "ok": not st["blocked"],
                "note": None if not st["blocked"] else "; ".join(st["reasons"]),
                "outstanding": st["outstanding"], "limit": st["limit"],
                "overdue_count": st["overdue_count"],
            })
        return Response({"rows": rows})
