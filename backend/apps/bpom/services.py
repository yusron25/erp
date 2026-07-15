"""Pembuatan laporan BPOM OOT (Obat-Obat Tertentu) bulanan.

Dua laporan, meniru template unggah BPOM:
  - PM (Pemasukan / barang masuk)  -> dari Tagihan Pembelian (VendorBill)
  - PY (Penyaluran / barang keluar) -> dari Faktur Penjualan (SalesInvoice)

Format meniru file contoh: sheet + kolom persis, tanggal sebagai serial Excel,
plus sheet master 'KotaKab' (dan 'Obat Jadi' untuk PM).
"""
import calendar
import io
from datetime import date
from decimal import Decimal

EXCEL_EPOCH = date(1899, 12, 30)

# --- Header kolom (persis template BPOM) ---
PM_HEADERS = [
    "NO", "JENIS TRANSAKSI *", "TANGGAL PEMASUKAN *", "KODE OBAT JADI *", "JUMLAH *",
    "BATCH *", "TANGGAL EXPIRED *", "NOMOR FAKTUR", "SUMBER", "KETERANGAN",
    "ID KOTA/KAB SUMBER", "NAMA KOTA/KAB SUMBER", "NAMA PROVINSI SUMBER",
]
PY_HEADERS = [
    "NO", "JENIS DISTRIBUSI *", "TANGGAL DISTRIBUSI *", "KODE OBAT JADI *", "JUMLAH OBAT JADI *",
    "BATCH OBAT JADI *", "TANGGAL EXPIRED *", "NOMOR FAKTUR *", "TUJUAN *", "ALAMAT*",
    "KETERANGAN/PERUNTUKAN", "ID KOTA/KAB TUJUAN", "NAMA KOTA/KAB TUJUAN", "PROVINSI TUJUAN",
]
KOTAKAB_HEADERS = ["ID KOTA/KAB", "NAMA KOTA/KAB", "ID PROVINSI", "NAMA PROVINSI"]
OBATJADI_HEADERS = ["KODE OBAT JADI", "NAMA OBAT JADI"]


def _serial(d):
    """Tanggal -> serial Excel (seperti pada template). Kosong bila None."""
    if not d:
        return ""
    return (d - EXCEL_EPOCH).days


def _num(v):
    """Angka (mis. jumlah): int bila bulat, float bila pecahan, "" bila kosong."""
    if v in (None, ""):
        return ""
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    s = str(v).strip()
    if s.isdigit():
        return int(s)
    return s


def _code(v):
    """Kode Obat Jadi (BPOM): pertahankan persis. Numerik biasa ditulis sebagai
    angka (sesuai template), tetapi kode ber-nol-di-depan atau sangat panjang
    dipertahankan sebagai teks agar tidak berubah nilainya."""
    if v in (None, ""):
        return ""
    s = str(v).strip()
    if s.isdigit() and len(s) <= 15 and not (len(s) > 1 and s[0] == "0"):
        return int(s)
    return s


def month_range(year, month):
    last = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last)


def _city_fields(partner):
    city = getattr(partner, "city", None)
    if city is None:
        return "", "", ""
    return city.code, city.name, city.province_name


def pemasukan_rows(company, year, month):
    """Baris laporan Pemasukan dari tagihan pembelian terposting/lunas, produk OOT."""
    from apps.purchasing.models import VendorBill

    start, end = month_range(year, month)
    bills = (
        VendorBill.objects.filter(
            company=company, status__in=[VendorBill.Status.POSTED, VendorBill.Status.PAID],
            date__gte=start, date__lte=end,
        )
        .select_related("partner", "partner__city")
        .prefetch_related("lines", "lines__product", "lines__batch")
        .order_by("date", "id")
    )
    rows = []
    n = 0
    for bill in bills:
        for ln in bill.lines.all():
            if not ln.product or not ln.product.is_oot:
                continue
            n += 1
            b = ln.batch
            cid, cname, prov = _city_fields(bill.partner)
            rows.append([
                n, "Penerimaan", _serial(bill.date), _code(ln.product.bpom_code), _num(ln.quantity),
                (b.batch_number if b else ""), _serial(b.expiry_date if b else None),
                bill.ext_number or bill.number, bill.partner.name, bill.partner.address or "",
                _num(cid), cname, prov,
            ])
    return rows


def penyaluran_rows(company, year, month):
    """Baris laporan Penyaluran dari faktur penjualan terposting/lunas, produk OOT."""
    from apps.invoicing.models import SalesInvoice

    start, end = month_range(year, month)
    invoices = (
        SalesInvoice.objects.filter(
            company=company, status__in=[SalesInvoice.Status.POSTED, SalesInvoice.Status.PAID],
            date__gte=start, date__lte=end,
        )
        .select_related("partner", "partner__city")
        .prefetch_related("lines", "lines__product", "lines__batch")
        .order_by("date", "id")
    )
    rows = []
    n = 0
    for inv in invoices:
        for ln in inv.lines.all():
            if not ln.product or not ln.product.is_oot:
                continue
            n += 1
            b = ln.batch
            cid, cname, prov = _city_fields(inv.partner)
            rows.append([
                n, "Dalam Negeri", _serial(inv.date), _code(ln.product.bpom_code), _num(ln.quantity),
                (b.batch_number if b else ""), _serial(b.expiry_date if b else None),
                inv.number, inv.partner.name, inv.partner.address or "", "",
                _num(cid), cname, prov,
            ])
    return rows


def kotakab_rows():
    from apps.core.models import Region

    return [[r.code, r.name, r.province_code, r.province_name]
            for r in Region.objects.all().order_by("name")]


def obatjadi_rows(company):
    from apps.core.models import Product

    return [[_code(p.bpom_code), p.name]
            for p in Product.objects.filter(company=company, is_oot=True).order_by("name")]


def report_warnings(company, year, month):
    """Peringatan kelengkapan data sebelum unduh (produk OOT tanpa kode, mitra tanpa kota)."""
    pm = pemasukan_rows(company, year, month)
    py = penyaluran_rows(company, year, month)
    warns = []
    # index kolom: KODE OBAT JADI=3, ID KOTA/KAB=10(PM)/11(PY), BATCH=5
    def scan(rows, code_i, city_i, label):
        no_code = sum(1 for r in rows if r[code_i] in ("", None))
        no_city = sum(1 for r in rows if r[city_i] in ("", None))
        no_batch = sum(1 for r in rows if r[5] in ("", None))
        if no_code:
            warns.append(f"{label}: {no_code} baris tanpa Kode Obat Jadi (BPOM).")
        if no_city:
            warns.append(f"{label}: {no_city} baris tanpa Kota/Kab mitra.")
        if no_batch:
            warns.append(f"{label}: {no_batch} baris tanpa Batch/ED.")
    scan(pm, 3, 10, "Pemasukan")
    scan(py, 3, 11, "Penyaluran")
    return {"pemasukan_count": len(pm), "penyaluran_count": len(py), "warnings": warns}


# --- Penulis workbook (multi-sheet) ---

def build_xlsx(sheets):
    """sheets = [(name, headers, rows)] -> bytes .xlsx (openpyxl)."""
    from openpyxl import Workbook

    wb = Workbook()
    wb.remove(wb.active)
    for name, headers, rows in sheets:
        ws = wb.create_sheet(title=name[:31])
        ws.append(headers)
        for r in rows:
            ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_xls(sheets):
    """sheets = [(name, headers, rows)] -> bytes .xls (xlwt, BIFF)."""
    import xlwt

    wb = xlwt.Workbook(encoding="utf-8")
    for name, headers, rows in sheets:
        ws = wb.add_sheet(name[:31])
        for c, h in enumerate(headers):
            ws.write(0, c, h)
        for ri, row in enumerate(rows, start=1):
            for ci, val in enumerate(row):
                # Sel .xls (BIFF) maksimal 32767 karakter — potong string terlalu panjang.
                if isinstance(val, str) and len(val) > 32767:
                    val = val[:32767]
                ws.write(ri, ci, val)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_pemasukan(company, year, month, fmt="xlsx"):
    sheets = [
        ("Pemasukan", PM_HEADERS, pemasukan_rows(company, year, month)),
        ("KotaKab", KOTAKAB_HEADERS, kotakab_rows()),
        ("Obat Jadi", OBATJADI_HEADERS, obatjadi_rows(company)),
    ]
    return build_xls(sheets) if fmt == "xls" else build_xlsx(sheets)


def build_penyaluran(company, year, month, fmt="xlsx"):
    sheets = [
        ("Penggunaan", PY_HEADERS, penyaluran_rows(company, year, month)),
        ("KotaKab", KOTAKAB_HEADERS, kotakab_rows()),
    ]
    return build_xls(sheets) if fmt == "xls" else build_xlsx(sheets)
