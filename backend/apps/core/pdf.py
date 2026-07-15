"""Helper PDF bersama (ReportLab) — gaya, header perusahaan, format rupiah & terbilang."""
from io import BytesIO
from xml.sax.saxutils import escape as _xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate

_base = getSampleStyleSheet()
STYLES = {
    "title": ParagraphStyle("title", parent=_base["Heading1"], fontSize=16, spaceAfter=2),
    "company": ParagraphStyle("company", parent=_base["Normal"], fontSize=12, leading=14),
    "small": ParagraphStyle("small", parent=_base["Normal"], fontSize=8.5, textColor=colors.HexColor("#555555"), leading=12),
    "normal": ParagraphStyle("normal", parent=_base["Normal"], fontSize=9.5, leading=13),
    "label": ParagraphStyle("label", parent=_base["Normal"], fontSize=8.5, textColor=colors.HexColor("#777777")),
    "right": ParagraphStyle("right", parent=_base["Normal"], fontSize=9.5, alignment=2),
    "italic": ParagraphStyle("italic", parent=_base["Italic"], fontSize=9),
}

ACCENT = colors.HexColor("#4f46e5")
LINE = colors.HexColor("#e6e8f0")


def esc(value):
    """Escape teks pengguna untuk ReportLab Paragraph (mencegah crash paraparser
    akibat '&', '<', '>' atau tag tak seimbang di teks bebas)."""
    if value is None:
        return ""
    return _xml_escape(str(value))


def esc_multiline(value):
    """Seperti esc() namun mempertahankan pemisah baris sebagai <br/>."""
    return esc(value).replace("\n", "<br/>")


def rupiah(n):
    return "Rp " + f"{int(round(float(n or 0))):,}".replace(",", ".")


def terbilang(n):
    """Bilangan bulat → kata (Bahasa Indonesia)."""
    n = int(round(float(n or 0)))
    if n == 0:
        return "nol"
    angka = ["", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh", "sebelas"]

    def helper(x):
        if x < 12:
            return angka[x]
        if x < 20:
            return helper(x - 10) + " belas"
        if x < 100:
            return helper(x // 10) + " puluh" + ((" " + helper(x % 10)) if x % 10 else "")
        if x < 200:
            return "seratus" + ((" " + helper(x - 100)) if x - 100 else "")
        if x < 1000:
            return helper(x // 100) + " ratus" + ((" " + helper(x % 100)) if x % 100 else "")
        if x < 2000:
            return "seribu" + ((" " + helper(x - 1000)) if x - 1000 else "")
        if x < 1_000_000:
            return helper(x // 1000) + " ribu" + ((" " + helper(x % 1000)) if x % 1000 else "")
        if x < 1_000_000_000:
            return helper(x // 1_000_000) + " juta" + ((" " + helper(x % 1_000_000)) if x % 1_000_000 else "")
        if x < 1_000_000_000_000:
            return helper(x // 1_000_000_000) + " miliar" + ((" " + helper(x % 1_000_000_000)) if x % 1_000_000_000 else "")
        return helper(x // 1_000_000_000_000) + " triliun" + ((" " + helper(x % 1_000_000_000_000)) if x % 1_000_000_000_000 else "")

    return helper(n).strip()


def terbilang_rupiah(n):
    s = terbilang(n) + " rupiah"
    return s[0].upper() + s[1:]


def company_header(company):
    if company is None:
        return [Paragraph("Perusahaan", STYLES["company"])]
    out = [Paragraph(f"<b>{esc(company.name)}</b>", STYLES["company"])]
    if company.address:
        out.append(Paragraph(esc_multiline(company.address), STYLES["small"]))
    meta = []
    if company.npwp:
        meta.append(f"NPWP: {esc(company.npwp)}")
    if company.phone:
        meta.append(esc(company.phone))
    if company.email:
        meta.append(esc(company.email))
    if meta:
        out.append(Paragraph(" · ".join(meta), STYLES["small"]))
    return out


def build_pdf(flowables, title="Dokumen"):
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        topMargin=18 * mm, bottomMargin=18 * mm, leftMargin=16 * mm, rightMargin=16 * mm,
        title=title,
    )
    doc.build(flowables)
    return buf.getvalue()
