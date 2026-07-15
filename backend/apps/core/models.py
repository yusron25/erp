"""
Master data & model dasar yang dipakai seluruh modul.

Konvensi penting:
- `TimeStampedModel`  : base abstrak dengan created_at/updated_at.
- `CompanyOwnedModel` : base abstrak untuk semua entitas milik perusahaan
                        (punya FK `company`). Modul lain WAJIB mewarisi ini
                        agar data ter-scope ke perusahaan.
"""
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models

MAX_UPLOAD_MB = 5


def validate_file_size(f):
    if f.size and f.size > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValidationError(f"Ukuran file maksimal {MAX_UPLOAD_MB} MB.")


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class CompanyOwnedModel(TimeStampedModel):
    company = models.ForeignKey(
        "core.Company",
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_set",
    )

    class Meta:
        abstract = True


class User(AbstractUser):
    """User kustom dengan peran (RBAC sederhana)."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        ACCOUNTANT = "accountant", "Akuntan"
        STAFF = "staff", "Staf"
        VIEWER = "viewer", "Viewer"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STAFF)
    phone = models.CharField(max_length=30, blank=True)
    # 2FA (TOTP / authenticator app). Secret disimpan terenkripsi (Fernet); lihat apps/core/twofa.py.
    totp_secret = models.CharField(max_length=255, blank=True)
    totp_enabled = models.BooleanField(default=False)

    def __str__(self):
        return self.get_full_name() or self.username


class Company(TimeStampedModel):
    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=200, blank=True)
    npwp = models.CharField("NPWP", max_length=25, blank=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    currency = models.CharField(max_length=3, default="IDR")
    fiscal_year_start_month = models.PositiveSmallIntegerField(default=1)
    logo = models.ImageField(
        upload_to="company/", blank=True, null=True,
        validators=[validate_file_size, FileExtensionValidator(["png", "jpg", "jpeg", "webp"])],
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Companies"
        ordering = ["name"]

    def __str__(self):
        return self.name


class FiscalYear(TimeStampedModel):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="fiscal_years")
    year = models.PositiveIntegerField()
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-year"]
        unique_together = [("company", "year")]

    def __str__(self):
        return f"{self.company} — {self.year}"


class Period(TimeStampedModel):
    """Periode akuntansi (biasanya bulanan)."""

    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name="periods")
    name = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ["start_date"]

    def __str__(self):
        return self.name


class Region(TimeStampedModel):
    """Master Kota/Kabupaten (kode resmi BPOM) — dipakai lokasi Mitra & laporan OOT."""

    code = models.PositiveIntegerField("ID Kota/Kab", unique=True)
    name = models.CharField(max_length=120)
    province_code = models.PositiveIntegerField("ID Provinsi")
    province_name = models.CharField(max_length=120)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} — {self.province_name}"


class Partner(CompanyOwnedModel):
    """Mitra: pelanggan dan/atau pemasok."""

    class Kind(models.TextChoices):
        CUSTOMER = "customer", "Pelanggan"
        VENDOR = "vendor", "Pemasok"
        BOTH = "both", "Pelanggan & Pemasok"

    code = models.CharField(max_length=30, blank=True)
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.CUSTOMER)
    npwp = models.CharField("NPWP", max_length=25, blank=True)
    nik = models.CharField("NIK", max_length=20, blank=True)
    address = models.TextField(blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    city = models.ForeignKey(
        "core.Region", on_delete=models.SET_NULL, null=True, blank=True, related_name="partners",
        help_text="Kota/Kabupaten (untuk laporan BPOM); provinsi otomatis mengikuti.",
    )
    credit_limit = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        help_text="Batas kredit pelanggan; 0 = tanpa batas",
    )
    price_level = models.PositiveSmallIntegerField(
        default=1,
        help_text="Tingkat harga pelanggan (1–5) untuk daftar harga bertingkat.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class UnitOfMeasure(CompanyOwnedModel):
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=80)

    class Meta:
        verbose_name = "Unit of Measure"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(CompanyOwnedModel):
    class Kind(models.TextChoices):
        GOODS = "goods", "Barang"
        SERVICE = "service", "Jasa"

    code = models.CharField(max_length=40, blank=True)
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.GOODS)
    bpom_code = models.CharField("Kode Obat Jadi (BPOM)", max_length=40, blank=True)
    is_oot = models.BooleanField("Obat-Obat Tertentu (OOT)", default=False, help_text="Wajib dilaporkan ke BPOM (OOT/Prekursor).")
    uom = models.ForeignKey(
        UnitOfMeasure, on_delete=models.SET_NULL, null=True, blank=True, related_name="products"
    )
    sale_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    purchase_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    # Akun & pajak default (lazy ref agar tidak ada import melingkar antar-modul).
    income_account = models.ForeignKey(
        "accounting.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="income_products"
    )
    expense_account = models.ForeignKey(
        "accounting.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="expense_products"
    )
    sale_tax = models.ForeignKey(
        "core.TaxCode", on_delete=models.SET_NULL, null=True, blank=True, related_name="sale_products"
    )
    purchase_tax = models.ForeignKey(
        "core.TaxCode", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_products"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


# Jumlah tingkat harga (level) yang didukung daftar harga bertingkat.
PRICE_LEVEL_CHOICES = [(i, f"Level {i}") for i in range(1, 6)]


class ProductPrice(CompanyOwnedModel):
    """Daftar harga bertingkat: harga jual sebuah produk untuk tiap level (1–5).

    Pelanggan diberi `price_level`; harga baris penjualan otomatis mengambil
    harga level pelanggan tersebut (lihat apps.core.pricing.resolve_price).
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="price_levels")
    level = models.PositiveSmallIntegerField(choices=PRICE_LEVEL_CHOICES, default=1)
    price = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["product", "level"]
        unique_together = [("product", "level")]

    def __str__(self):
        return f"{self.product} L{self.level} = {self.price}"


class CustomerProductPrice(CompanyOwnedModel):
    """Harga khusus per-pelanggan untuk sebuah produk (mengalahkan daftar level)."""

    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name="special_prices")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="customer_prices")
    price = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["partner", "product"]
        unique_together = [("partner", "product")]

    def __str__(self):
        return f"{self.partner} / {self.product} = {self.price}"


class TaxCode(CompanyOwnedModel):
    """Kode pajak terpusat: dipakai Invoicing, Purchasing, dan modul Tax."""

    class TaxType(models.TextChoices):
        PPN = "ppn", "PPN"
        PPH = "pph", "PPh"

    class Nature(models.TextChoices):
        OUTPUT = "output", "Keluaran"
        INPUT = "input", "Masukan"
        WITHHOLDING = "withholding", "Pemotongan"

    code = models.CharField(max_length=30)
    name = models.CharField(max_length=120)
    tax_type = models.CharField(max_length=10, choices=TaxType.choices, default=TaxType.PPN)
    nature = models.CharField(max_length=15, choices=Nature.choices, default=Nature.OUTPUT)
    rate = models.DecimalField(max_digits=6, decimal_places=2, default=0, help_text="Persen, mis. 11.00")
    account = models.ForeignKey(
        "accounting.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="tax_codes"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} ({self.rate}%)"


class AuditLog(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="audit_logs")
    action = models.CharField(max_length=20)
    model_name = models.CharField(max_length=120)
    object_id = models.CharField(max_length=64, blank=True)
    changes = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} {self.model_name}#{self.object_id}"
