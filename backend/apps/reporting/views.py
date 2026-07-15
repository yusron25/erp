"""
Custom Report builder — mesin laporan fleksibel namun AMAN (whitelist).

Klien tidak pernah mengirim nama field mentah; hanya kunci dari peta di bawah.
Perusahaan di-resolve dari ?company= atau Company.objects.first() (sama seperti
apps.accounting.reports). Hanya data POSTED yang diagregasi bila relevan.
"""
import csv

from django.db.models import Count, Sum
from django.http import HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounting.models import JournalLine
from apps.core.models import Company
from apps.inventory.models import StockMove
from apps.invoicing.models import SalesInvoice
from apps.purchasing.models import VendorBill


def _company(request):
    cid = request.query_params.get("company")
    if cid:
        return Company.objects.filter(id=cid).first()
    return Company.objects.first()


def _base_filter(source_key, company):
    """Filter dasar per sumber — company selalu diikat di sini."""
    if source_key == "journal_lines":
        return {"entry__is_posted": True, "entry__company": company}
    if source_key == "sales_invoices":
        return {"company": company, "status__in": ["posted", "paid"]}
    if source_key == "vendor_bills":
        return {"company": company, "status__in": ["posted", "paid"]}
    if source_key == "stock_moves":
        return {"company": company}
    return {}


# Whitelist konfigurasi sumber laporan.
# group_by[*].fields = daftar db-field yang diambil lewat .values();
#   fields[0] dijadikan kolom "label" & dipakai untuk .order_by().
REPORT_SOURCES = {
    "journal_lines": {
        "label": "Baris Jurnal",
        "model": JournalLine,
        "date_field": "entry__date",
        "group_by": {
            "account": {"label": "Akun", "fields": ["account__code", "account__name"]},
            "partner": {"label": "Mitra", "fields": ["partner__name"]},
        },
        "measures": {
            "debit": {"label": "Debit", "agg": Sum("debit")},
            "credit": {"label": "Kredit", "agg": Sum("credit")},
        },
    },
    "sales_invoices": {
        "label": "Faktur Penjualan",
        "model": SalesInvoice,
        "date_field": "date",
        "group_by": {
            "partner": {"label": "Mitra", "fields": ["partner__name"]},
            "status": {"label": "Status", "fields": ["status"]},
        },
        "measures": {
            "total": {"label": "Total", "agg": Sum("total")},
            "count": {"label": "Jumlah", "agg": Count("id")},
        },
    },
    "vendor_bills": {
        "label": "Tagihan Pembelian",
        "model": VendorBill,
        "date_field": "date",
        "group_by": {
            "partner": {"label": "Mitra", "fields": ["partner__name"]},
            "status": {"label": "Status", "fields": ["status"]},
        },
        "measures": {
            "total": {"label": "Total", "agg": Sum("total")},
            "count": {"label": "Jumlah", "agg": Count("id")},
        },
    },
    "stock_moves": {
        "label": "Mutasi Stok",
        "model": StockMove,
        "date_field": "date",
        "group_by": {
            "product": {"label": "Produk", "fields": ["product__name"]},
            "warehouse": {"label": "Gudang", "fields": ["warehouse__name"]},
            "move_type": {"label": "Tipe Mutasi", "fields": ["move_type"]},
        },
        "measures": {
            "quantity": {"label": "Kuantitas", "agg": Sum("quantity")},
            "count": {"label": "Jumlah", "agg": Count("id")},
        },
    },
}


class CustomReportMetaView(APIView):
    """Deskripsi sumber laporan yang tersedia untuk UI."""

    def get(self, request):
        sources = []
        for key, cfg in REPORT_SOURCES.items():
            sources.append({
                "key": key,
                "label": cfg["label"],
                "group_by": [
                    {"key": gk, "label": gv["label"]} for gk, gv in cfg["group_by"].items()
                ],
                "measures": [
                    {"key": mk, "label": mv["label"]} for mk, mv in cfg["measures"].items()
                ],
            })
        return Response({"sources": sources})


class CustomReportView(APIView):
    def get(self, request):
        source_key = request.query_params.get("source")
        group_key = request.query_params.get("group_by")

        cfg = REPORT_SOURCES.get(source_key)
        if cfg is None:
            return Response({"detail": "Sumber data tidak valid."}, status=400)

        group_cfg = cfg["group_by"].get(group_key)
        if group_cfg is None:
            return Response(
                {"detail": "Pengelompokan tidak valid untuk sumber ini."}, status=400
            )

        company = _company(request)

        # Filter dasar + rentang tanggal opsional pada date_field sumber.
        flt = _base_filter(source_key, company)
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        if date_from:
            flt[f"{cfg['date_field']}__gte"] = date_from
        if date_to:
            flt[f"{cfg['date_field']}__lte"] = date_to

        group_fields = group_cfg["fields"]
        measures = cfg["measures"]
        annotations = {mk: mv["agg"] for mk, mv in measures.items()}

        agg = (
            cfg["model"].objects.filter(**flt)
            .values(*group_fields)
            .annotate(**annotations)
            .order_by(group_fields[0])
        )

        # Susun kolom: kolom grup dulu (jadi satu "label"), lalu measures.
        columns = [{"key": "label", "label": group_cfg["label"]}]
        columns += [{"key": mk, "label": mv["label"]} for mk, mv in measures.items()]

        rows = []
        totals = {mk: 0 for mk in measures}
        for r in agg:
            label = " - ".join(
                str(r[f]) for f in group_fields if r.get(f) not in (None, "")
            )
            row = {"label": label}
            for mk in measures:
                val = r.get(mk) or 0
                row[mk] = val
                totals[mk] += val
            rows.append(row)

        # NB: gunakan 'export' (bukan 'format') karena 'format' direbut oleh
        # content-negotiation DRF dan akan menghasilkan 404 untuk nilai tak dikenal.
        if request.query_params.get("export") == "csv":
            return self._csv_response(columns, rows, totals, measures)

        return Response({"columns": columns, "rows": rows, "totals": totals})

    def _csv_response(self, columns, rows, totals, measures):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="custom_report.csv"'
        writer = csv.writer(response)
        writer.writerow([c["label"] for c in columns])
        for row in rows:
            writer.writerow([str(row[c["key"]]) for c in columns])
        # Baris total: kolom grup diberi label "Total", measures diisi jumlah.
        total_row = ["Total"]
        for mk in measures:
            total_row.append(str(totals[mk]))
        writer.writerow(total_row)
        return response
