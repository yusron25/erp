from datetime import timedelta
from decimal import Decimal

ZERO = Decimal("0")


def recompute_order_totals(order):
    subtotal = ZERO
    tax_total = ZERO
    for line in order.lines.all():
        subtotal += line.line_total
        if line.tax_code:
            tax_total += (line.line_total * line.tax_code.rate / Decimal("100")).quantize(Decimal("0.01"))
    order.subtotal = subtotal
    order.tax_total = tax_total
    order.total = subtotal + tax_total
    order.save(update_fields=["subtotal", "tax_total", "total"])
    return order


def next_so_number(order):
    prefix = f"SO/{order.date.year}/"
    from .models import SalesOrder

    count = SalesOrder.objects.filter(company=order.company, number__startswith=prefix).count()
    return f"{prefix}{count + 1:04d}"


def create_invoice_from_order(order):
    """Buat Faktur Penjualan (draft) dari Sales Order, salin baris."""
    from apps.invoicing.models import SalesInvoice, SalesInvoiceLine
    from apps.invoicing.services import recompute_invoice_totals

    invoice = SalesInvoice.objects.create(
        company=order.company,
        partner=order.partner,
        date=order.date,
        due_date=order.date + timedelta(days=30),
        status=SalesInvoice.Status.DRAFT,
        notes=f"Dari Sales Order {order.number}",
    )
    for ln in order.lines.all():
        SalesInvoiceLine.objects.create(
            invoice=invoice,
            product=ln.product,
            batch=ln.batch,
            description=ln.description,
            quantity=ln.quantity,
            unit_price=ln.unit_price,
            tax_code=ln.tax_code,
            line_total=ln.line_total,
        )
    recompute_invoice_totals(invoice)
    return invoice
