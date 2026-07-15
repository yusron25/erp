from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel


class ReturnReason(models.TextChoices):
    DAMAGED = "damaged", "Rusak"
    EXPIRED = "expired", "Kedaluwarsa"
    WRONG = "wrong", "Salah Kirim"
    OTHER = "other", "Lainnya"


class SalesReturn(CompanyOwnedModel):
    """Retur penjualan (dari pelanggan). Wajib merujuk faktur asal (struk pembelian).

    Saat diposting: stok barang MASUK kembali (per batch), piutang pelanggan
    berkurang (jurnal balik), dan batch tercatat agar bisa diretur ke pemasok."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        POSTED = "posted", "Terposting"

    partner = models.ForeignKey("core.Partner", on_delete=models.PROTECT, related_name="sales_returns")
    invoice = models.ForeignKey(
        "invoicing.SalesInvoice", on_delete=models.PROTECT, related_name="sales_returns",
        help_text="Faktur asal (bukti pembelian pelanggan).",
    )
    number = models.CharField(max_length=40, blank=True)
    date = models.DateField()
    reason = models.CharField(max_length=10, choices=ReturnReason.choices, default=ReturnReason.DAMAGED)
    warehouse = models.ForeignKey(
        "inventory.Warehouse", on_delete=models.PROTECT, null=True, blank=True, related_name="sales_returns"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    subtotal = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    journal_entry = models.ForeignKey(
        "accounting.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_returns"
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.number or f"RETJ#{self.pk}"


class SalesReturnLine(TimeStampedModel):
    sales_return = models.ForeignKey(SalesReturn, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("core.Product", on_delete=models.PROTECT, related_name="sales_return_lines")
    batch = models.ForeignKey(
        "inventory.Batch", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_return_lines",
        help_text="Batch/lot barang yang diretur (untuk ketertelusuran ke pemasok).",
    )
    description = models.CharField(max_length=200, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_code = models.ForeignKey(
        "core.TaxCode", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_return_lines"
    )
    line_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.sales_return} - {self.product}"


class PurchaseReturn(CompanyOwnedModel):
    """Retur pembelian (ke pemasok). Bisa dibuat dari retur penjualan agar
    barang rusak/ED dikembalikan ke pemasok asal berdasarkan batch."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        POSTED = "posted", "Terposting"

    partner = models.ForeignKey("core.Partner", on_delete=models.PROTECT, related_name="purchase_returns")
    number = models.CharField(max_length=40, blank=True)
    date = models.DateField()
    reason = models.CharField(max_length=10, choices=ReturnReason.choices, default=ReturnReason.DAMAGED)
    warehouse = models.ForeignKey(
        "inventory.Warehouse", on_delete=models.PROTECT, null=True, blank=True, related_name="purchase_returns"
    )
    source_sales_return = models.ForeignKey(
        SalesReturn, on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_returns"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    subtotal = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    journal_entry = models.ForeignKey(
        "accounting.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_returns"
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.number or f"RETB#{self.pk}"


class PurchaseReturnLine(TimeStampedModel):
    purchase_return = models.ForeignKey(PurchaseReturn, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("core.Product", on_delete=models.PROTECT, related_name="purchase_return_lines")
    batch = models.ForeignKey(
        "inventory.Batch", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_return_lines"
    )
    description = models.CharField(max_length=200, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_code = models.ForeignKey(
        "core.TaxCode", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_return_lines"
    )
    line_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.purchase_return} - {self.product}"
