from decimal import Decimal

from apps.accounting.services import ZERO, create_posted_journal, get_account, require_account

from .models import VendorBill, VendorPayment


def recompute_bill_totals(bill):
    subtotal = ZERO
    tax_total = ZERO
    for line in bill.lines.all():
        subtotal += line.line_total
        if line.tax_code:
            tax_total += (line.line_total * line.tax_code.rate / Decimal("100")).quantize(Decimal("0.01"))
    bill.subtotal = subtotal
    bill.tax_total = tax_total
    bill.total = subtotal + tax_total
    bill.save(update_fields=["subtotal", "tax_total", "total"])
    return bill


def next_bill_number(bill):
    prefix = f"BILL/{bill.date.year}/"
    count = VendorBill.objects.filter(company=bill.company, number__startswith=prefix).count()
    return f"{prefix}{count + 1:04d}"


def post_vendor_bill(bill):
    """Dr Beban (per akun); Dr PPN Masukan; Cr Hutang Usaha."""
    company = bill.company
    ap = require_account(company, "Hutang Usaha", code="2-1110", name_contains="Hutang Usaha", account_type="liability")
    ppn_in = get_account(company, code="1-1500", name_contains="PPN Masukan", account_type="asset")

    expense = {}
    for line in bill.lines.all():
        acc = line.product.expense_account if (line.product and line.product.expense_account_id) else None
        if acc is None:
            acc = require_account(company, "Beban Operasional", code="6-1400", name_contains="Beban Operasional", account_type="expense")
        bucket = expense.setdefault(acc.id, {"account": acc, "amount": ZERO})
        bucket["amount"] += line.line_total

    lines = []
    for r in expense.values():
        lines.append({
            "account": r["account"], "debit": r["amount"], "credit": ZERO,
            "partner": bill.partner, "description": "Beban pembelian",
        })
    if bill.tax_total > ZERO and ppn_in:
        lines.append({
            "account": ppn_in, "debit": bill.tax_total, "credit": ZERO,
            "partner": bill.partner, "description": "PPN Masukan",
        })
    lines.append({
        "account": ap, "debit": ZERO, "credit": bill.total,
        "partner": bill.partner, "description": f"Hutang {bill.number}",
    })

    return create_posted_journal(
        company, bill.date, f"Tagihan Pembelian {bill.number}", lines,
        source_module="purchasing", source_id=bill.pk, reference=bill.number,
    )


def post_vendor_payment(payment):
    """Dr Hutang Usaha; Cr Kas/Bank."""
    company = payment.company
    ap = require_account(company, "Hutang Usaha", code="2-1110", name_contains="Hutang Usaha", account_type="liability")
    is_cash = payment.method.lower() in ("kas", "tunai", "cash")
    cash = require_account(
        company, "Kas/Bank",
        code="1-1110" if is_cash else "1-1120",
        account_type="asset",
    )
    lines = [
        {"account": ap, "debit": payment.amount, "credit": ZERO, "partner": payment.partner, "description": "Pelunasan hutang"},
        {"account": cash, "debit": ZERO, "credit": payment.amount, "partner": payment.partner, "description": "Pembayaran ke pemasok"},
    ]
    return create_posted_journal(
        company, payment.date, f"Pembayaran ke {payment.partner}", lines,
        source_module="purchasing", source_id=payment.pk,
    )
