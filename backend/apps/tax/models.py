from django.core.validators import FileExtensionValidator
from django.db import models

from apps.core.models import CompanyOwnedModel, validate_file_size


class FakturPajak(CompanyOwnedModel):
    class Nature(models.TextChoices):
        OUTPUT = "output", "Keluaran"
        INPUT = "input", "Masukan"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ISSUED = "issued", "Issued"
        REPORTED = "reported", "Reported"

    nature = models.CharField(max_length=10, choices=Nature.choices, default=Nature.OUTPUT)
    partner = models.ForeignKey(
        "core.Partner", on_delete=models.SET_NULL, null=True, blank=True, related_name="faktur_pajak"
    )
    faktur_number = models.CharField(max_length=40, blank=True)
    date = models.DateField()
    npwp = models.CharField("NPWP", max_length=25, blank=True)
    dpp = models.DecimalField(
        max_digits=18, decimal_places=2, default=0, help_text="Dasar Pengenaan Pajak"
    )
    ppn = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    sales_invoice = models.ForeignKey(
        "invoicing.SalesInvoice", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="faktur_pajak",
    )
    vendor_bill = models.ForeignKey(
        "purchasing.VendorBill", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="faktur_pajak",
    )

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.faktur_number or f"FP#{self.pk}"


class WithholdingTax(CompanyOwnedModel):
    class PphType(models.TextChoices):
        PPH_21 = "21", "PPh 21"
        PPH_22 = "22", "PPh 22"
        PPH_23 = "23", "PPh 23"
        PPH_4_2 = "4_2", "PPh 4(2)"
        PPH_26 = "26", "PPh 26"

    pph_type = models.CharField(max_length=4, choices=PphType.choices, default=PphType.PPH_23)
    partner = models.ForeignKey(
        "core.Partner", on_delete=models.SET_NULL, null=True, blank=True, related_name="withholding_taxes"
    )
    date = models.DateField()
    base_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    rate = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    bukti_potong_number = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.bukti_potong_number or f"PPh {self.get_pph_type_display()}#{self.pk}"


class TaxPeriod(CompanyOwnedModel):
    name = models.CharField(max_length=40)
    month = models.PositiveSmallIntegerField()
    year = models.PositiveIntegerField()
    is_reported = models.BooleanField(default=False)

    class Meta:
        ordering = ["-year", "-month"]

    def __str__(self):
        return self.name


class EfakturExport(CompanyOwnedModel):
    period = models.CharField(max_length=20)
    file = models.FileField(
        upload_to="efaktur/", null=True, blank=True,
        validators=[validate_file_size, FileExtensionValidator(["csv", "xml", "txt"])],
    )
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"e-Faktur {self.period}"
