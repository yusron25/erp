"""
Laporan keuangan — dihitung dari JournalLine pada jurnal yang sudah diposting.

Semua endpoint menerima query param opsional:
  - company   : id perusahaan (default: perusahaan pertama)
  - date_from : YYYY-MM-DD
  - date_to   : YYYY-MM-DD  (untuk Neraca = "per tanggal")
"""
from decimal import Decimal

from django.db.models import Sum
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Company

from .models import Account, JournalLine

ZERO = Decimal("0")


def _company_id(request):
    cid = request.query_params.get("company")
    if cid:
        return cid
    company = Company.objects.first()
    return company.id if company else None


def _base_lines(request):
    flt = {"entry__is_posted": True, "entry__company_id": _company_id(request)}
    date_from = request.query_params.get("date_from")
    date_to = request.query_params.get("date_to")
    if date_from:
        flt["entry__date__gte"] = date_from
    if date_to:
        flt["entry__date__lte"] = date_to
    return JournalLine.objects.filter(**flt)


# Tanda saldo normal per tipe akun.
def _normal_balance(account_type, debit, credit):
    if account_type in ("asset", "expense"):
        return debit - credit
    return credit - debit


class TrialBalanceView(APIView):
    def get(self, request):
        agg = (
            _base_lines(request)
            .values("account", "account__code", "account__name", "account__account_type")
            .annotate(debit=Sum("debit"), credit=Sum("credit"))
            .order_by("account__code")
        )
        rows, total_debit, total_credit = [], ZERO, ZERO
        for r in agg:
            debit = r["debit"] or ZERO
            credit = r["credit"] or ZERO
            rows.append({
                "account_id": r["account"],
                "code": r["account__code"],
                "name": r["account__name"],
                "type": r["account__account_type"],
                "debit": debit,
                "credit": credit,
                "balance": debit - credit,
            })
            total_debit += debit
            total_credit += credit
        return Response({
            "rows": rows,
            "total_debit": total_debit,
            "total_credit": total_credit,
            "balanced": total_debit == total_credit,
        })


class GeneralLedgerView(APIView):
    def get(self, request):
        qs = _base_lines(request).select_related("entry", "account")
        account_id = request.query_params.get("account")
        if account_id:
            qs = qs.filter(account_id=account_id)
        qs = qs.order_by("account__code", "entry__date", "id")

        rows = []
        running = {}
        for ln in qs:
            acc = ln.account_id
            running.setdefault(acc, ZERO)
            running[acc] += ln.debit - ln.credit
            rows.append({
                "account_id": acc,
                "code": ln.account.code,
                "name": ln.account.name,
                "date": ln.entry.date,
                "number": ln.entry.number or f"JE#{ln.entry_id}",
                "description": ln.description or ln.entry.description,
                "debit": ln.debit,
                "credit": ln.credit,
                "balance": running[acc],
            })
        return Response({"rows": rows})


class IncomeStatementView(APIView):
    def get(self, request):
        agg = (
            _base_lines(request)
            .filter(account__account_type__in=["income", "expense"])
            .values("account__code", "account__name", "account__account_type")
            .annotate(debit=Sum("debit"), credit=Sum("credit"))
            .order_by("account__code")
        )
        income, expense = [], []
        total_income, total_expense = ZERO, ZERO
        for r in agg:
            debit = r["debit"] or ZERO
            credit = r["credit"] or ZERO
            amount = _normal_balance(r["account__account_type"], debit, credit)
            item = {"code": r["account__code"], "name": r["account__name"], "amount": amount}
            if r["account__account_type"] == "income":
                income.append(item)
                total_income += amount
            else:
                expense.append(item)
                total_expense += amount
        return Response({
            "income": income,
            "expense": expense,
            "total_income": total_income,
            "total_expense": total_expense,
            "net_income": total_income - total_expense,
        })


class BalanceSheetView(APIView):
    def get(self, request):
        lines = _base_lines(request)
        agg = (
            lines
            .values("account__code", "account__name", "account__account_type")
            .annotate(debit=Sum("debit"), credit=Sum("credit"))
            .order_by("account__code")
        )
        sections = {"asset": [], "liability": [], "equity": []}
        totals = {"asset": ZERO, "liability": ZERO, "equity": ZERO}
        net_income = ZERO
        for r in agg:
            debit = r["debit"] or ZERO
            credit = r["credit"] or ZERO
            atype = r["account__account_type"]
            amount = _normal_balance(atype, debit, credit)
            if atype in sections:
                sections[atype].append(
                    {"code": r["account__code"], "name": r["account__name"], "amount": amount}
                )
                totals[atype] += amount
            elif atype == "income":
                net_income += amount
            elif atype == "expense":
                net_income -= amount

        # Laba berjalan masuk ke ekuitas agar neraca seimbang.
        total_equity = totals["equity"] + net_income
        total_liab_equity = totals["liability"] + total_equity
        return Response({
            "asset": sections["asset"],
            "liability": sections["liability"],
            "equity": sections["equity"],
            "current_earnings": net_income,
            "total_asset": totals["asset"],
            "total_liability": totals["liability"],
            "total_equity": total_equity,
            "total_liability_equity": total_liab_equity,
            "balanced": totals["asset"] == total_liab_equity,
        })
