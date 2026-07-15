import csv
from decimal import Decimal

from django.http import HttpResponse
from django.db.models import Sum
from django.utils.dateparse import parse_date
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Company

from .models import FakturPajak, WithholdingTax

ZERO = Decimal("0")

PPH_LABEL = {"21": "PPh 21", "22": "PPh 22", "23": "PPh 23", "4_2": "PPh 4(2)", "26": "PPh 26"}


def _company_id(request):
    cid = request.query_params.get("company")
    if cid:
        return cid
    company = Company.objects.first()
    return company.id if company else None


def _range(request):
    return (
        parse_date(request.query_params.get("date_from") or ""),
        parse_date(request.query_params.get("date_to") or ""),
    )


class PPNRecapView(APIView):
    """SPT Masa PPN: PPN Keluaran - PPN Masukan = kurang/(lebih) bayar."""

    def get(self, request):
        cid = _company_id(request)
        df, dt = _range(request)

        def agg(nature):
            qs = FakturPajak.objects.filter(company_id=cid, nature=nature)
            if df:
                qs = qs.filter(date__gte=df)
            if dt:
                qs = qs.filter(date__lte=dt)
            a = qs.aggregate(dpp=Sum("dpp"), ppn=Sum("ppn"))
            return a["dpp"] or ZERO, a["ppn"] or ZERO, qs.count()

        dpp_out, ppn_out, n_out = agg("output")
        dpp_in, ppn_in, n_in = agg("input")
        return Response({
            "dpp_keluaran": dpp_out, "ppn_keluaran": ppn_out, "count_keluaran": n_out,
            "dpp_masukan": dpp_in, "ppn_masukan": ppn_in, "count_masukan": n_in,
            "kurang_bayar": ppn_out - ppn_in,
        })


class PPhRecapView(APIView):
    def get(self, request):
        cid = _company_id(request)
        df, dt = _range(request)
        qs = WithholdingTax.objects.filter(company_id=cid)
        if df:
            qs = qs.filter(date__gte=df)
        if dt:
            qs = qs.filter(date__lte=dt)
        rows = qs.values("pph_type").annotate(base=Sum("base_amount"), amount=Sum("amount")).order_by("pph_type")
        data = [{
            "pph_type": r["pph_type"],
            "label": PPH_LABEL.get(r["pph_type"], r["pph_type"]),
            "base": r["base"] or ZERO,
            "amount": r["amount"] or ZERO,
        } for r in rows]
        return Response({"rows": data, "total": sum((d["amount"] for d in data), ZERO)})


class EfakturCSVView(APIView):
    """
    Ekspor Faktur Pajak Keluaran ke CSV (format dasar).
    Catatan: kolom perlu dipetakan ke template resmi e-Faktur/Coretax DJP terkini
    sebelum diunggah — skema DJP dapat berubah.
    """

    def get(self, request):
        cid = _company_id(request)
        df, dt = _range(request)
        qs = FakturPajak.objects.filter(company_id=cid, nature="output").select_related("partner", "sales_invoice")
        if df:
            qs = qs.filter(date__gte=df)
        if dt:
            qs = qs.filter(date__lte=dt)

        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="efaktur_keluaran.csv"'
        writer = csv.writer(resp)
        writer.writerow(["NOMOR_FAKTUR", "TANGGAL", "NPWP", "NAMA", "DPP", "PPN", "REFERENSI"])
        for f in qs.order_by("date", "id"):
            writer.writerow([
                f.faktur_number,
                f.date.isoformat(),
                f.npwp,
                f.partner.name if f.partner else "",
                f.dpp,
                f.ppn,
                f.sales_invoice.number if f.sales_invoice_id else "",
            ])
        return resp
