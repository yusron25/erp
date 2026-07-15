from datetime import date

from django.http import HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Company

from . import services

CONTENT_TYPES = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
}
MONTH_ID = ["", "JANUARI", "FEBRUARI", "MARET", "APRIL", "MEI", "JUNI",
            "JULI", "AGUSTUS", "SEPTEMBER", "OKTOBER", "NOVEMBER", "DESEMBER"]


def _params(request):
    today = date.today()
    try:
        year = int(request.query_params.get("year") or today.year)
        month = int(request.query_params.get("month") or today.month)
    except ValueError:
        year, month = today.year, today.month
    if not (1 <= month <= 12):
        month = today.month
    if not (2000 <= year <= 9999):
        year = today.year
    return year, month


class BpomPreviewView(APIView):
    """Ringkasan jumlah baris & peringatan kelengkapan sebelum unduh."""

    def get(self, request):
        company = Company.objects.first()
        year, month = _params(request)
        data = services.report_warnings(company, year, month) if company else {"pemasukan_count": 0, "penyaluran_count": 0, "warnings": []}
        data.update({"year": year, "month": month, "month_label": MONTH_ID[month]})
        return Response(data)


class BpomDownloadView(APIView):
    """Unduh laporan: ?report=pemasukan|penyaluran & ?ext=xlsx|xls & ?year=&month=.

    Catatan: pakai `ext`, BUKAN `format` — `format` adalah parameter khusus DRF
    (negosiasi konten) yang akan memicu 404 bila nilainya bukan renderer terdaftar."""

    def get(self, request):
        company = Company.objects.first()
        if company is None:
            return Response({"detail": "Perusahaan belum diatur."}, status=400)
        year, month = _params(request)
        report = request.query_params.get("report", "pemasukan")
        fmt = request.query_params.get("ext", "xlsx")
        if fmt not in CONTENT_TYPES:
            fmt = "xlsx"
        if report == "penyaluran":
            content = services.build_penyaluran(company, year, month, fmt)
            prefix = "PY"
        else:
            content = services.build_pemasukan(company, year, month, fmt)
            prefix = "PM"
        fname = f"{year} {MONTH_ID[month]} {prefix} - OOT.{fmt}"
        resp = HttpResponse(content, content_type=CONTENT_TYPES[fmt])
        resp["Content-Disposition"] = f'attachment; filename="{fname}"'
        return resp
