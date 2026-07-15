from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel


class Warehouse(CompanyOwnedModel):
    code = models.CharField(max_length=20, blank=True)
    name = models.CharField(max_length=120)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False, help_text="Gudang default untuk mutasi otomatis dari penjualan/pembelian.")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Batch(CompanyOwnedModel):
    """Batch / lot barang farmasi — untuk pemantauan masa berlaku (ED) & ketertelusuran.

    Dibuat otomatis saat barang masuk dari tagihan pembelian; tim gudang mengisi
    nomor batch, tanggal kedaluwarsa, dan status QC. Retur ke pemasok memakai
    `supplier` batch ini untuk tahu ke mana barang dikembalikan.
    """

    class QCStatus(models.TextChoices):
        PENDING = "pending", "Menunggu Pemeriksaan"
        PASSED = "passed", "Lolos QC"
        FAILED = "failed", "Gagal QC / Karantina"

    product = models.ForeignKey("core.Product", on_delete=models.PROTECT, related_name="batches")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="batches")
    batch_number = models.CharField(max_length=80)
    mfg_date = models.DateField("Tanggal produksi", null=True, blank=True)
    expiry_date = models.DateField("Kedaluwarsa (ED)", null=True, blank=True)
    supplier = models.ForeignKey(
        "core.Partner", on_delete=models.SET_NULL, null=True, blank=True, related_name="supplied_batches"
    )
    source_reference = models.CharField(max_length=120, blank=True, help_text="No. tagihan pembelian sumber")
    initial_qty = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    qc_status = models.CharField(max_length=10, choices=QCStatus.choices, default=QCStatus.PENDING)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["expiry_date", "batch_number"]

    def __str__(self):
        return f"{self.product} / {self.batch_number}"


class StockMove(CompanyOwnedModel):
    class MoveType(models.TextChoices):
        IN = "in", "Masuk"
        OUT = "out", "Keluar"

    product = models.ForeignKey(
        "core.Product", on_delete=models.PROTECT, related_name="stock_moves"
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name="stock_moves"
    )
    batch = models.ForeignKey(
        Batch, on_delete=models.SET_NULL, null=True, blank=True, related_name="stock_moves"
    )
    date = models.DateField()
    move_type = models.CharField(max_length=3, choices=MoveType.choices)
    quantity = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    reference = models.CharField(max_length=120, blank=True)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.product} {self.move_type} {self.quantity}"


class StockOpname(CompanyOwnedModel):
    """Stok opname (perhitungan fisik). Saat diposting, selisih dengan sistem
    dibukukan sebagai StockMove penyesuaian (masuk/keluar)."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft / Penghitungan"
        POSTED = "posted", "Terposting"

    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="opnames")
    number = models.CharField(max_length=40, blank=True)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.number or f"OPNAME#{self.pk}"


class StockOpnameLine(TimeStampedModel):
    opname = models.ForeignKey(StockOpname, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("core.Product", on_delete=models.PROTECT, related_name="opname_lines")
    batch = models.ForeignKey(
        Batch, on_delete=models.SET_NULL, null=True, blank=True, related_name="opname_lines"
    )
    system_qty = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    counted_qty = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    @property
    def difference(self):
        return self.counted_qty - self.system_qty

    def __str__(self):
        return f"{self.opname} - {self.product}"
