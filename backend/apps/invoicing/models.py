from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel


class SalesInvoice(CompanyOwnedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        POSTED = "posted", "Posted"
        PAID = "paid", "Paid"
        CANCELLED = "cancelled", "Cancelled"

    partner = models.ForeignKey(
        "core.Partner", on_delete=models.PROTECT, related_name="sales_invoices"
    )
    number = models.CharField(max_length=40, blank=True)
    date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    currency = models.CharField(max_length=3, default="IDR")
    subtotal = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    journal_entry = models.ForeignKey(
        "accounting.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="sales_invoices",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.number or f"INV#{self.pk}"


class SalesInvoiceLine(TimeStampedModel):
    invoice = models.ForeignKey(SalesInvoice, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "core.Product", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_invoice_lines"
    )
    batch = models.ForeignKey(
        "inventory.Batch", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_invoice_lines",
        help_text="Batch/lot yang disalurkan (untuk laporan BPOM & mutasi stok).",
    )
    description = models.CharField(max_length=200, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_code = models.ForeignKey(
        "core.TaxCode", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_invoice_lines"
    )
    line_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.invoice} - {self.description}"


class CustomerPayment(CompanyOwnedModel):
    partner = models.ForeignKey(
        "core.Partner", on_delete=models.PROTECT, related_name="customer_payments"
    )
    date = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    method = models.CharField(max_length=40, blank=True)
    reference = models.CharField(max_length=120, blank=True)
    journal_entry = models.ForeignKey(
        "accounting.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="customer_payments",
    )

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.partner} - {self.amount}"


class InvoiceTemplate(CompanyOwnedModel):
    """Template tampilan faktur PDF yang dapat dikustomisasi pengguna.

    Satu template ditandai default (is_default) dan dipakai oleh cetakan faktur."""

    class PaperSize(models.TextChoices):
        A4 = "A4", "A4"
        LETTER = "LETTER", "Letter"

    name = models.CharField(max_length=120, default="Template Faktur")
    is_default = models.BooleanField(default=False)
    title_text = models.CharField(max_length=80, default="FAKTUR PENJUALAN")
    accent_color = models.CharField(max_length=7, default="#4f46e5", help_text="Warna aksen hex, mis. #4f46e5")
    show_logo = models.BooleanField(default=True)
    show_terbilang = models.BooleanField(default=True)
    show_signature = models.BooleanField(default=True)
    signature_label = models.CharField(max_length=120, blank=True, default="Hormat kami,")
    signature_name = models.CharField(max_length=120, blank=True)
    header_note = models.CharField(max_length=300, blank=True)
    footer_note = models.CharField(max_length=300, blank=True, default="Terima kasih atas kepercayaan Anda.")
    terms = models.TextField(blank=True, help_text="Syarat & ketentuan (tampil di kaki faktur).")
    bank_info = models.TextField(blank=True, help_text="Informasi rekening pembayaran.")
    paper_size = models.CharField(max_length=8, choices=PaperSize.choices, default=PaperSize.A4)

    class Meta:
        ordering = ["-is_default", "name"]

    def __str__(self):
        return f"{self.name}{' (default)' if self.is_default else ''}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Pastikan hanya satu default per perusahaan.
        if self.is_default:
            InvoiceTemplate.objects.filter(company=self.company).exclude(pk=self.pk).update(is_default=False)

    @classmethod
    def get_default(cls, company):
        return (
            cls.objects.filter(company=company, is_default=True).first()
            or cls.objects.filter(company=company).first()
        )


class CreditNote(CompanyOwnedModel):
    partner = models.ForeignKey(
        "core.Partner", on_delete=models.PROTECT, related_name="credit_notes"
    )
    date = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.partner} - {self.amount}"
