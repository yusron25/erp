"""Posting retur penjualan & pembelian: stok, jurnal balik, ketertelusuran batch."""
from decimal import Decimal

from apps.accounting.services import ZERO, create_posted_journal, require_account

from .models import PurchaseReturn, SalesReturn


def _recompute(doc):
    subtotal = ZERO
    tax_total = ZERO
    for line in doc.lines.all():
        subtotal += line.line_total
        if line.tax_code:
            tax_total += (line.line_total * line.tax_code.rate / Decimal("100")).quantize(Decimal("0.01"))
    doc.subtotal = subtotal
    doc.tax_total = tax_total
    doc.total = subtotal + tax_total
    doc.save(update_fields=["subtotal", "tax_total", "total"])
    return doc


def recompute_sales_return_totals(doc):
    return _recompute(doc)


def recompute_purchase_return_totals(doc):
    return _recompute(doc)


def _next_number(model, company, date, prefix_letter):
    prefix = f"{prefix_letter}/{date.year}/"
    count = model.objects.filter(company=company, number__startswith=prefix).count()
    return f"{prefix}{count + 1:04d}"


def next_sales_return_number(doc):
    return _next_number(SalesReturn, doc.company, doc.date, "RETJ")


def next_purchase_return_number(doc):
    return _next_number(PurchaseReturn, doc.company, doc.date, "RETB")


def _default_warehouse(company):
    from apps.inventory.services import default_warehouse

    return default_warehouse(company)


def validate_sales_return_quantities(ret):
    """Pastikan qty retur per produk tidak melebihi qty faktur asal dikurangi retur terposting lain."""
    from collections import defaultdict

    invoice = ret.invoice
    invoiced = defaultdict(lambda: ZERO)
    for ln in invoice.lines.all():
        if ln.product_id:
            invoiced[ln.product_id] += ln.quantity or ZERO
    already = defaultdict(lambda: ZERO)
    others = SalesReturn.objects.filter(invoice=invoice, status=SalesReturn.Status.POSTED).exclude(pk=ret.pk)
    for other in others.prefetch_related("lines"):
        for ln in other.lines.all():
            if ln.product_id:
                already[ln.product_id] += ln.quantity or ZERO
    requested = defaultdict(lambda: ZERO)
    for ln in ret.lines.all():
        if ln.product_id:
            requested[ln.product_id] += ln.quantity or ZERO
    for pid, qty in requested.items():
        allowed = invoiced.get(pid, ZERO) - already.get(pid, ZERO)
        if qty > allowed:
            from apps.core.models import Product
            name = Product.objects.filter(pk=pid).values_list("name", flat=True).first() or pid
            raise ValueError(
                f"Qty retur untuk '{name}' ({qty}) melebihi sisa yang boleh diretur "
                f"dari faktur {invoice.number} (maks {allowed})."
            )


def validate_purchase_return_quantities(ret):
    """Pastikan qty retur ke pemasok tidak melebihi stok batch yang tersedia."""
    from collections import defaultdict

    from apps.inventory.services import batch_on_hand

    per_batch = defaultdict(lambda: ZERO)
    for ln in ret.lines.all():
        if ln.batch_id:
            per_batch[ln.batch] += ln.quantity or ZERO
    for batch, qty in per_batch.items():
        oh = batch_on_hand(batch)
        if qty > oh:
            raise ValueError(
                f"Qty retur ({qty}) untuk batch {batch.batch_number} melebihi stok tersedia ({oh})."
            )


def post_sales_return(ret):
    """Jurnal balik penjualan: Dr Pendapatan; Dr PPN Keluaran; Cr Piutang Usaha.
    Stok barang MASUK kembali (per batch)."""
    company = ret.company
    validate_sales_return_quantities(ret)
    ar = require_account(company, "Piutang Usaha", code="1-1210", name_contains="Piutang Usaha", account_type="asset")
    # Akun pajak wajib ada bila retur mengandung PPN (cegah jurnal tak seimbang).
    ppn = (require_account(company, "PPN Keluaran", code="2-1210", name_contains="PPN Keluaran", account_type="liability")
           if ret.tax_total > ZERO else None)

    revenue = {}
    for line in ret.lines.all():
        acc = line.product.income_account if (line.product and line.product.income_account_id) else None
        if acc is None:
            acc = require_account(company, "Pendapatan Penjualan", code="4-1100", name_contains="Pendapatan", account_type="income")
        bucket = revenue.setdefault(acc.id, {"account": acc, "amount": ZERO})
        bucket["amount"] += line.line_total

    lines = []
    for r in revenue.values():
        lines.append({"account": r["account"], "debit": r["amount"], "credit": ZERO,
                      "partner": ret.partner, "description": "Retur penjualan"})
    if ret.tax_total > ZERO and ppn:
        lines.append({"account": ppn, "debit": ret.tax_total, "credit": ZERO,
                      "partner": ret.partner, "description": "Pembalikan PPN Keluaran"})
    lines.append({"account": ar, "debit": ZERO, "credit": ret.total,
                  "partner": ret.partner, "description": f"Retur {ret.number}"})

    entry = create_posted_journal(
        company, ret.date, f"Retur Penjualan {ret.number}", lines,
        source_module="returns", source_id=ret.pk, reference=ret.number,
    )

    # Stok masuk kembali per batch.
    from apps.inventory.models import StockMove
    warehouse = ret.warehouse or _default_warehouse(company)
    if warehouse:
        for line in ret.lines.all():
            if not line.product or line.product.kind != "goods" or not line.quantity:
                continue
            StockMove.objects.create(
                company=company, product=line.product, warehouse=warehouse, batch=line.batch,
                date=ret.date, move_type=StockMove.MoveType.IN, quantity=line.quantity,
                reference=ret.number, note="Retur penjualan (barang masuk)",
            )
    return entry


def post_purchase_return(ret):
    """Jurnal balik pembelian: Dr Hutang Usaha; Cr Beban; Cr PPN Masukan.
    Stok barang KELUAR (dikembalikan ke pemasok, per batch)."""
    company = ret.company
    validate_purchase_return_quantities(ret)
    ap = require_account(company, "Hutang Usaha", code="2-1110", name_contains="Hutang Usaha", account_type="liability")
    ppn_in = (require_account(company, "PPN Masukan", code="1-1500", name_contains="PPN Masukan", account_type="asset")
              if ret.tax_total > ZERO else None)

    expense = {}
    for line in ret.lines.all():
        acc = line.product.expense_account if (line.product and line.product.expense_account_id) else None
        if acc is None:
            acc = require_account(company, "Beban Operasional", code="6-1400", name_contains="Beban Operasional", account_type="expense")
        bucket = expense.setdefault(acc.id, {"account": acc, "amount": ZERO})
        bucket["amount"] += line.line_total

    lines = [{"account": ap, "debit": ret.total, "credit": ZERO,
              "partner": ret.partner, "description": f"Retur {ret.number}"}]
    for r in expense.values():
        lines.append({"account": r["account"], "debit": ZERO, "credit": r["amount"],
                      "partner": ret.partner, "description": "Retur pembelian"})
    if ret.tax_total > ZERO and ppn_in:
        lines.append({"account": ppn_in, "debit": ZERO, "credit": ret.tax_total,
                      "partner": ret.partner, "description": "Pembalikan PPN Masukan"})

    entry = create_posted_journal(
        company, ret.date, f"Retur Pembelian {ret.number}", lines,
        source_module="returns", source_id=ret.pk, reference=ret.number,
    )

    from apps.inventory.models import StockMove
    fallback_wh = ret.warehouse or _default_warehouse(company)
    for line in ret.lines.all():
        if not line.product or line.product.kind != "goods" or not line.quantity:
            continue
        # Keluarkan dari gudang tempat batch berada; jatuh ke gudang retur bila batch tak diketahui.
        warehouse = line.batch.warehouse if (line.batch_id and line.batch.warehouse_id) else fallback_wh
        if warehouse is None:
            continue
        StockMove.objects.create(
            company=company, product=line.product, warehouse=warehouse, batch=line.batch,
            date=ret.date, move_type=StockMove.MoveType.OUT, quantity=line.quantity,
            reference=ret.number, note="Retur pembelian (barang keluar)",
        )
    return entry


def build_purchase_return_from_sales_return(sret):
    """Buat draft retur pembelian dari retur penjualan, dikelompokkan per pemasok batch."""
    from collections import defaultdict

    from .models import PurchaseReturnLine

    by_supplier = defaultdict(list)
    for line in sret.lines.all():
        supplier = line.batch.supplier if (line.batch and line.batch.supplier_id) else None
        by_supplier[supplier].append(line)

    created = []
    for supplier, group in by_supplier.items():
        if supplier is None:
            continue  # tak ada info pemasok batch → tak bisa diretur otomatis
        pret = PurchaseReturn.objects.create(
            company=sret.company, partner=supplier, date=sret.date, reason=sret.reason,
            warehouse=sret.warehouse, source_sales_return=sret,
            notes=f"Dari retur penjualan {sret.number}",
        )
        for line in group:
            price = line.product.purchase_price if line.product else line.unit_price
            PurchaseReturnLine.objects.create(
                purchase_return=pret, product=line.product, batch=line.batch,
                description=line.description, quantity=line.quantity, unit_price=price,
                line_total=(line.quantity or ZERO) * (price or ZERO),
            )
        recompute_purchase_return_totals(pret)
        created.append(pret)
    return created
