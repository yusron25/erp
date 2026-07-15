"""Integrasi stok otomatis dari dokumen penjualan/pembelian, termasuk batch."""


def default_warehouse(company):
    """Gudang default (is_default), atau gudang aktif pertama bila tak ada."""
    from .models import Warehouse

    return (
        Warehouse.objects.filter(company=company, is_active=True, is_default=True).first()
        or Warehouse.objects.filter(company=company, is_active=True).first()
    )


def _make_batch_number(reference, product):
    base = (reference or "BATCH").replace("/", "-")
    code = product.code or f"P{product.id}"
    return f"{base}-{code}"[:80]


def record_stock_for_lines(company, doc_date, move_type, lines, reference="", partner=None):
    """
    Buat StockMove untuk baris dokumen — hanya produk berjenis 'goods'.
    move_type "out" (penjualan) / "in" (pembelian). Lewati jika belum ada gudang.

    Untuk barang MASUK, sekaligus dibuatkan Batch (lot) — nomor batch sementara &
    ED dikosongkan agar diisi/diverifikasi tim gudang. Mengembalikan jumlah mutasi.
    """
    from .models import Batch, StockMove

    warehouse = default_warehouse(company)
    if warehouse is None:
        return 0

    source = "penjualan" if move_type == "out" else "pembelian"
    created = 0
    for line in lines:
        product = getattr(line, "product", None)
        if product is None or product.kind != "goods" or not line.quantity:
            continue
        if move_type == "in":
            # Penerimaan: buat batch baru & tautkan ke baris (untuk laporan BPOM).
            batch = Batch.objects.create(
                company=company,
                product=product,
                warehouse=warehouse,
                batch_number=_make_batch_number(reference, product),
                supplier=partner,
                source_reference=reference,
                initial_qty=line.quantity,
                qc_status=Batch.QCStatus.PENDING,
            )
            if hasattr(line, "batch_id"):
                line.batch = batch
                line.save(update_fields=["batch"])
        else:
            # Penyaluran: pakai batch yang dipilih pada baris (bila ada).
            batch = getattr(line, "batch", None)
        # Barang keluar dibukukan dari gudang tempat batch berada (bila diketahui).
        move_warehouse = batch.warehouse if (move_type == "out" and batch and batch.warehouse_id) else warehouse
        StockMove.objects.create(
            company=company,
            product=product,
            warehouse=move_warehouse,
            batch=batch,
            date=doc_date,
            move_type=move_type,
            quantity=line.quantity,
            reference=reference,
            note=f"Otomatis dari {source}",
        )
        created += 1
    return created


def validate_sales_dispatch(lines):
    """Validasi baris penjualan bila memilih batch: cegah salur batch karantina,
    dan cegah over-salur (qty > stok batch) untuk produk OOT/BPOM.
    Mengembalikan pesan error (str) atau None bila lolos."""
    from .models import Batch

    for line in lines:
        b = getattr(line, "batch", None)
        if b is None:
            continue
        if b.qc_status == Batch.QCStatus.FAILED:
            return f"Batch {b.batch_number} berstatus karantina/gagal QC — tidak boleh disalurkan."
        product = getattr(line, "product", None)
        if product is not None and getattr(product, "is_oot", False):
            oh = batch_on_hand(b)
            if (line.quantity or 0) > oh:
                return (f"Stok batch {b.batch_number} tidak cukup untuk produk OOT "
                        f"'{product.name}': diminta {line.quantity}, tersedia {oh}.")
    return None


def next_opname_number(opname):
    from .models import StockOpname

    prefix = f"OPN/{opname.date.year}/"
    count = StockOpname.objects.filter(company=opname.company, number__startswith=prefix).count()
    return f"{prefix}{count + 1:04d}"


def post_stock_opname(opname):
    """Bukukan selisih tiap baris opname sebagai StockMove penyesuaian."""
    from decimal import Decimal

    from .models import StockMove

    ZERO = Decimal("0")
    created = 0
    for line in opname.lines.all():
        diff = (line.counted_qty or ZERO) - (line.system_qty or ZERO)
        if diff == ZERO:
            continue
        StockMove.objects.create(
            company=opname.company,
            product=line.product,
            warehouse=opname.warehouse,
            batch=line.batch,
            date=opname.date,
            move_type=StockMove.MoveType.IN if diff > 0 else StockMove.MoveType.OUT,
            quantity=abs(diff),
            reference=opname.number,
            note="Penyesuaian stok opname",
        )
        created += 1
    return created


def batch_on_hand(batch):
    """Sisa stok sebuah batch = sum(masuk) - sum(keluar) pada batch tsb."""
    from decimal import Decimal

    from django.db.models import Sum

    from .models import StockMove

    agg = (
        StockMove.objects.filter(batch=batch)
        .values("move_type")
        .annotate(q=Sum("quantity"))
    )
    net = Decimal("0")
    for row in agg:
        q = row["q"] or Decimal("0")
        net += q if row["move_type"] == StockMove.MoveType.IN else -q
    return net
