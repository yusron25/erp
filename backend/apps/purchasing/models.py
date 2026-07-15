from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel


class PurchaseOrder(CompanyOwnedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"
        RECEIVED = "received", "Received"
        CANCELLED = "cancelled", "Cancelled"

    partner = models.ForeignKey(
        "core.Partner", on_delete=models.PROTECT, related_name="purchase_orders"
    )
    number = models.CharField(max_length=40, blank=True)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.number or f"PO#{self.pk}"


class VendorBill(CompanyOwnedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        POSTED = "posted", "Posted"
        PAID = "paid", "Paid"
        CANCELLED = "cancelled", "Cancelled"

    partner = models.ForeignKey(
        "core.Partner", on_delete=models.PROTECT, related_name="vendor_bills"
    )
    number = models.CharField(max_length=40, blank=True)
    ext_number = models.CharField("No. Faktur Pemasok", max_length=60, blank=True, help_text="Nomor faktur asli dari pemasok (untuk laporan BPOM).")
    date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    subtotal = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    journal_entry = models.ForeignKey(
        "accounting.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="vendor_bills",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.number or f"BILL#{self.pk}"


class VendorBillLine(TimeStampedModel):
    bill = models.ForeignKey(VendorBill, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "core.Product", on_delete=models.SET_NULL, null=True, blank=True, related_name="vendor_bill_lines"
    )
    batch = models.ForeignKey(
        "inventory.Batch", on_delete=models.SET_NULL, null=True, blank=True, related_name="vendor_bill_lines",
        help_text="Batch yang dibuat saat penerimaan (untuk laporan BPOM).",
    )
    description = models.CharField(max_length=200, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_code = models.ForeignKey(
        "core.TaxCode", on_delete=models.SET_NULL, null=True, blank=True, related_name="vendor_bill_lines"
    )
    line_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.bill} - {self.description}"


class VendorDocument(CompanyOwnedModel):
    """Dokumen legal/izin pemasok dengan masa berlaku (untuk syarat kelayakan purchasing)."""

    class DocType(models.TextChoices):
        NPWP = "NPWP", "NPWP"
        NIB = "NIB", "NIB / Izin Usaha"
        PKP = "PKP", "Pengukuhan PKP"
        CDOB = "CDOB", "Sertifikat CDOB"
        IZIN_PBF = "IZIN_PBF", "Izin PBF"
        LAINNYA = "LAINNYA", "Lainnya"

    partner = models.ForeignKey(
        "core.Partner", on_delete=models.CASCADE, related_name="vendor_documents"
    )
    doc_type = models.CharField(max_length=12, choices=DocType.choices)
    number = models.CharField(max_length=80, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True, help_text="Kosongkan bila tidak kedaluwarsa")

    class Meta:
        ordering = ["partner", "doc_type"]

    def __str__(self):
        return f"{self.partner} - {self.doc_type}"


class VendorPayment(CompanyOwnedModel):
    partner = models.ForeignKey(
        "core.Partner", on_delete=models.PROTECT, related_name="vendor_payments"
    )
    date = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    method = models.CharField(max_length=40, blank=True)
    journal_entry = models.ForeignKey(
        "accounting.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="vendor_payments",
    )

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.partner} - {self.amount}"
