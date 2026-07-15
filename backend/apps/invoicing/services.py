from decimal import Decimal

from apps.accounting.services import ZERO, create_posted_journal, get_account, require_account

from .models import CustomerPayment, SalesInvoice


def recompute_invoice_totals(invoice):
    subtotal = ZERO
    tax_total = ZERO
    for line in invoice.lines.all():
        subtotal += line.line_total
        if line.tax_code:
            tax_total += (line.line_total * line.tax_code.rate / Decimal("100")).quantize(Decimal("0.01"))
    invoice.subtotal = subtotal
    invoice.tax_total = tax_total
    invoice.total = subtotal + tax_total
    invoice.save(update_fields=["subtotal", "tax_total", "total"])
    return invoice


def next_invoice_number(invoice):
    prefix = f"INV/{invoice.date.year}/"
    count = SalesInvoice.objects.filter(company=invoice.company, number__startswith=prefix).count()
    return f"{prefix}{count + 1:04d}"


def post_sales_invoice(invoice):
    """Dr Piutang Usaha; Cr Pendapatan (per akun); Cr PPN Keluaran."""
    company = invoice.company
    ar = require_account(company, "Piutang Usaha", code="1-1210", name_contains="Piutang Usaha", account_type="asset")
    ppn = get_account(company, code="2-1210", name_contains="PPN Keluaran", account_type="liability")

    revenue = {}
    for line in invoice.lines.all():
        acc = line.product.income_account if (line.product and line.product.income_account_id) else None
        if acc is None:
            acc = require_account(company, "Pendapatan Penjualan", code="4-1100", name_contains="Pendapatan", account_type="income")
        bucket = revenue.setdefault(acc.id, {"account": acc, "amount": ZERO})
        bucket["amount"] += line.line_total

    lines = [{
        "account": ar, "debit": invoice.total, "credit": ZERO,
        "partner": invoice.partner, "description": f"Piutang {invoice.number}",
    }]
    for r in revenue.values():
        lines.append({
            "account": r["account"], "debit": ZERO, "credit": r["amount"],
            "partner": invoice.partner, "description": "Pendapatan penjualan",
        })
    if invoice.tax_total > ZERO and ppn:
        lines.append({
            "account": ppn, "debit": ZERO, "credit": invoice.tax_total,
            "partner": invoice.partner, "description": "PPN Keluaran",
        })

    return create_posted_journal(
        company, invoice.date, f"Faktur Penjualan {invoice.number}", lines,
        source_module="invoicing", source_id=invoice.pk, reference=invoice.number,
    )


def post_customer_payment(payment):
    """Dr Kas/Bank; Cr Piutang Usaha."""
    company = payment.company
    ar = require_account(company, "Piutang Usaha", code="1-1210", name_contains="Piutang Usaha", account_type="asset")
    is_cash = payment.method.lower() in ("kas", "tunai", "cash")
    cash = require_account(
        company, "Kas/Bank",
        code="1-1110" if is_cash else "1-1120",
        account_type="asset",
    )
    lines = [
        {"account": cash, "debit": payment.amount, "credit": ZERO, "partner": payment.partner, "description": "Penerimaan pembayaran"},
        {"account": ar, "debit": ZERO, "credit": payment.amount, "partner": payment.partner, "description": "Pelunasan piutang"},
    ]
    return create_posted_journal(
        company, payment.date, f"Pembayaran dari {payment.partner}", lines,
        source_module="invoicing", source_id=payment.pk, reference=payment.reference,
    )
