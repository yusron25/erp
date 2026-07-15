"""Kontrol kredit pelanggan: blokir transaksi bila melewati batas kredit atau ada tunggakan jatuh tempo."""
from datetime import date
from decimal import Decimal

from django.db.models import Q, Sum
from rest_framework.exceptions import ValidationError

from .models import SalesInvoice

ZERO = Decimal("0")


def customer_status(customer):
    today = date.today()
    posted = SalesInvoice.objects.filter(partner=customer, status=SalesInvoice.Status.POSTED)
    outstanding = posted.aggregate(s=Sum("total"))["s"] or ZERO
    # Faktur tanpa due_date dianggap jatuh tempo pada tanggal fakturnya (hindari NULL lolos).
    overdue_qs = posted.filter(Q(due_date__lt=today) | Q(due_date__isnull=True, date__lt=today))
    overdue_amount = overdue_qs.aggregate(s=Sum("total"))["s"] or ZERO
    overdue_count = overdue_qs.count()
    limit = customer.credit_limit or ZERO
    over_limit = bool(limit) and outstanding >= limit
    reasons = []
    if overdue_count:
        reasons.append(f"{overdue_count} faktur telah jatuh tempo & belum dibayar (Rp {overdue_amount:,.0f})")
    if over_limit:
        reasons.append(f"piutang berjalan Rp {outstanding:,.0f} telah mencapai batas kredit Rp {limit:,.0f}")
    return {
        "outstanding": outstanding, "overdue_count": overdue_count, "overdue_amount": overdue_amount,
        "limit": limit, "over_limit": over_limit, "blocked": bool(reasons), "reasons": reasons,
    }


def ensure_customer_can_transact(customer, new_amount=ZERO):
    st = customer_status(customer)
    reasons = list(st["reasons"])
    # Transaksi baru yang akan mencapai/menembus batas kredit juga diblokir (konsisten dengan >=).
    if st["limit"] and (st["outstanding"] + (new_amount or ZERO)) >= st["limit"] and not st["over_limit"]:
        reasons.append(
            f"transaksi ini akan membuat piutang (Rp {st['outstanding'] + new_amount:,.0f}) melebihi batas kredit Rp {st['limit']:,.0f}"
        )
    if reasons:
        raise ValidationError({
            "detail": f"Transaksi untuk pelanggan '{customer.name}' diblokir: " + "; ".join(reasons) + ".",
            "credit_blocked": True,
        })
