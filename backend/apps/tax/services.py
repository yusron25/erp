"""Layanan modul pajak: generate Faktur Pajak dari transaksi & penomoran."""
from decimal import Decimal

ZERO = Decimal("0")


def generate_faktur_pajak(company, nature, date_from=None, date_to=None):
    """
    Buat Faktur Pajak dari dokumen terposting yang ber-PPN dan belum punya Faktur Pajak.
    nature="output" → dari Faktur Penjualan; "input" → dari Tagihan Pembelian.
    """
    from apps.invoicing.models import SalesInvoice
    from apps.purchasing.models import VendorBill

    from .models import FakturPajak

    created = []
    if nature == "output":
        qs = SalesInvoice.objects.filter(
            company=company, status__in=["posted", "paid"], tax_total__gt=0
        ).select_related("partner")
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        for inv in qs:
            if FakturPajak.objects.filter(sales_invoice=inv).exists():
                continue
            created.append(FakturPajak.objects.create(
                company=company, nature="output", partner=inv.partner, date=inv.date,
                npwp=inv.partner.npwp, dpp=inv.subtotal, ppn=inv.tax_total,
                sales_invoice=inv, status="draft",
            ))
    else:
        qs = VendorBill.objects.filter(
            company=company, status__in=["posted", "paid"], tax_total__gt=0
        ).select_related("partner")
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        for bill in qs:
            if FakturPajak.objects.filter(vendor_bill=bill).exists():
                continue
            created.append(FakturPajak.objects.create(
                company=company, nature="input", partner=bill.partner, date=bill.date,
                npwp=bill.partner.npwp, dpp=bill.subtotal, ppn=bill.tax_total,
                vendor_bill=bill, status="draft",
            ))
    return created


def next_bukti_potong_number(company, d):
    from .models import WithholdingTax

    prefix = f"BP/{d.year}/"
    count = WithholdingTax.objects.filter(company=company, bukti_potong_number__startswith=prefix).count()
    return f"{prefix}{count + 1:04d}"
