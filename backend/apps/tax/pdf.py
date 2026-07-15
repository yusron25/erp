from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from apps.core.pdf import ACCENT, STYLES, build_pdf, company_header, rupiah, terbilang_rupiah

PPH_LABEL = {"21": "PPh Pasal 21", "22": "PPh Pasal 22", "23": "PPh Pasal 23", "4_2": "PPh Pasal 4 ayat (2)", "26": "PPh Pasal 26"}


def bukti_potong_pdf(wht):
    company = wht.company
    el = []
    el += company_header(company)
    el.append(Spacer(1, 6 * mm))
    el.append(Paragraph("BUKTI PEMOTONGAN PPh", STYLES["title"]))

    meta = Table([
        [Paragraph("Nomor", STYLES["label"]), Paragraph(wht.bukti_potong_number or "-", STYLES["normal"]),
         Paragraph("Tanggal", STYLES["label"]), Paragraph(wht.date.strftime("%d/%m/%Y"), STYLES["normal"])],
        [Paragraph("Jenis", STYLES["label"]), Paragraph(PPH_LABEL.get(wht.pph_type, wht.pph_type), STYLES["normal"]),
         "", ""],
    ], colWidths=[22 * mm, 60 * mm, 25 * mm, 40 * mm])
    meta.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    el.append(meta)
    el.append(Spacer(1, 4 * mm))

    p = wht.partner
    el.append(Paragraph("Dipotong dari", STYLES["label"]))
    el.append(Paragraph(f"<b>{p.name if p else '-'}</b>", STYLES["normal"]))
    if p and p.npwp:
        el.append(Paragraph(f"NPWP: {p.npwp}", STYLES["small"]))
    el.append(Spacer(1, 4 * mm))

    tbl = Table([
        [Paragraph("<b>Dasar Pengenaan Pajak (DPP)</b>", STYLES["small"]), Paragraph("<b>Tarif</b>", STYLES["small"]), Paragraph("<b>PPh Dipotong</b>", STYLES["small"])],
        [Paragraph(rupiah(wht.base_amount), STYLES["right"]), Paragraph(f"{wht.rate:g}%", STYLES["right"]), Paragraph(rupiah(wht.amount), STYLES["right"])],
    ], colWidths=[90 * mm, 25 * mm, 57 * mm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 1), (-1, 1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("FONTNAME", (2, 1), (2, 1), "Helvetica-Bold"),
    ]))
    el.append(tbl)
    el.append(Spacer(1, 4 * mm))
    el.append(Paragraph(f"<i>Terbilang: {terbilang_rupiah(wht.amount)}</i>", STYLES["italic"]))
    el.append(Spacer(1, 12 * mm))

    sign = Table([
        [Paragraph("Dipotong oleh,", STYLES["small"])],
        [Spacer(1, 16 * mm)],
        [Paragraph(f"<b>{company.name if company else ''}</b>", STYLES["small"])],
    ], colWidths=[70 * mm])
    el.append(sign)
    return build_pdf(el, title=wht.bukti_potong_number or "Bukti Potong")
