from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from apps.core.pdf import LINE, STYLES, build_pdf, company_header, esc, esc_multiline, rupiah, terbilang_rupiah

from .models import InvoiceTemplate

STATUS_LABEL = {"draft": "DRAFT", "posted": "TERPOSTING", "paid": "LUNAS", "cancelled": "BATAL"}


def _accent(tpl):
    try:
        return colors.HexColor(tpl.accent_color) if tpl and tpl.accent_color else colors.HexColor("#4f46e5")
    except (ValueError, AttributeError):
        return colors.HexColor("#4f46e5")


def sales_invoice_pdf(invoice, tpl=None):
    company = invoice.company
    if tpl is None:
        tpl = InvoiceTemplate.get_default(company)
    accent = _accent(tpl)
    el = []
    el += company_header(company)
    if tpl and tpl.header_note:
        el.append(Paragraph(esc(tpl.header_note), STYLES["small"]))
    el.append(Spacer(1, 6 * mm))

    # Judul + meta
    title = (tpl.title_text if tpl and tpl.title_text else "FAKTUR PENJUALAN")
    el.append(Paragraph(esc(title), STYLES["title"]))
    meta = Table([
        [Paragraph("Nomor", STYLES["label"]), Paragraph(invoice.number or "-", STYLES["normal"]),
         Paragraph("Tanggal", STYLES["label"]), Paragraph(invoice.date.strftime("%d/%m/%Y"), STYLES["normal"])],
        [Paragraph("Status", STYLES["label"]), Paragraph(STATUS_LABEL.get(invoice.status, invoice.status), STYLES["normal"]),
         Paragraph("Jatuh Tempo", STYLES["label"]), Paragraph(invoice.due_date.strftime("%d/%m/%Y") if invoice.due_date else "-", STYLES["normal"])],
    ], colWidths=[22 * mm, 55 * mm, 25 * mm, 40 * mm])
    meta.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    el.append(meta)
    el.append(Spacer(1, 4 * mm))

    # Kepada
    p = invoice.partner
    el.append(Paragraph("Kepada", STYLES["label"]))
    el.append(Paragraph(f"<b>{esc(p.name)}</b>", STYLES["normal"]))
    if p.npwp:
        el.append(Paragraph(f"NPWP: {esc(p.npwp)}", STYLES["small"]))
    if p.address:
        el.append(Paragraph(esc_multiline(p.address), STYLES["small"]))
    el.append(Spacer(1, 4 * mm))

    # Tabel baris
    rows = [[Paragraph("<b>Deskripsi</b>", STYLES["small"]), Paragraph("<b>Qty</b>", STYLES["small"]),
             Paragraph("<b>Harga</b>", STYLES["small"]), Paragraph("<b>Jumlah</b>", STYLES["small"])]]
    for ln in invoice.lines.all():
        desc = ln.description or (ln.product.name if ln.product else "-")
        rows.append([
            Paragraph(esc(desc), STYLES["normal"]),
            Paragraph(f"{ln.quantity:g}", STYLES["right"]),
            Paragraph(rupiah(ln.unit_price), STYLES["right"]),
            Paragraph(rupiah(ln.line_total), STYLES["right"]),
        ])
    tbl = Table(rows, colWidths=[88 * mm, 18 * mm, 33 * mm, 33 * mm], repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), accent),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    el.append(tbl)
    el.append(Spacer(1, 2 * mm))

    # Total
    totals = Table([
        ["", "Subtotal", rupiah(invoice.subtotal)],
        ["", "PPN", rupiah(invoice.tax_total)],
        ["", "Total", rupiah(invoice.total)],
    ], colWidths=[106 * mm, 33 * mm, 33 * mm])
    totals.setStyle(TableStyle([
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("FONTSIZE", (1, 0), (-1, -1), 9.5),
        ("FONTNAME", (1, 2), (-1, 2), "Helvetica-Bold"),
        ("LINEABOVE", (1, 2), (-1, 2), 0.6, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    el.append(totals)
    el.append(Spacer(1, 4 * mm))
    if tpl is None or tpl.show_terbilang:
        el.append(Paragraph(f"<i>Terbilang: {esc(terbilang_rupiah(invoice.total))}</i>", STYLES["italic"]))
    if invoice.notes:
        el.append(Spacer(1, 3 * mm))
        el.append(Paragraph(f"Catatan: {esc(invoice.notes)}", STYLES["small"]))

    # Informasi bank & syarat (dari template)
    if tpl and tpl.bank_info:
        el.append(Spacer(1, 3 * mm))
        el.append(Paragraph("<b>Pembayaran:</b>", STYLES["small"]))
        el.append(Paragraph(esc_multiline(tpl.bank_info), STYLES["small"]))
    if tpl and tpl.terms:
        el.append(Spacer(1, 3 * mm))
        el.append(Paragraph("<b>Syarat &amp; Ketentuan:</b>", STYLES["small"]))
        el.append(Paragraph(esc_multiline(tpl.terms), STYLES["small"]))

    # Tanda tangan
    if tpl is None or tpl.show_signature:
        el.append(Spacer(1, 10 * mm))
        label = (tpl.signature_label if tpl and tpl.signature_label else "Hormat kami,")
        name = (tpl.signature_name if tpl and tpl.signature_name else (company.name if company else ""))
        sig = Table([
            [Paragraph(esc(label), STYLES["small"])],
            [Spacer(1, 14 * mm)],
            [Paragraph(f"<b>{esc(name)}</b>", STYLES["small"])],
        ], colWidths=[70 * mm], hAlign="RIGHT")
        el.append(sig)

    if tpl and tpl.footer_note:
        el.append(Spacer(1, 4 * mm))
        el.append(Paragraph(f"<i>{esc(tpl.footer_note)}</i>", STYLES["small"]))

    return build_pdf(el, title=invoice.number or "Faktur Penjualan")
