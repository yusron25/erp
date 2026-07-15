from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel


class SalesOrder(CompanyOwnedModel):
    """Pesanan penjualan (bisa berperan sebagai penawaran saat draft) → jadikan Faktur."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft / Penawaran"
        CONFIRMED = "confirmed", "Dikonfirmasi"
        INVOICED = "invoiced", "Difakturkan"
        CANCELLED = "cancelled", "Batal"

    partner = models.ForeignKey("core.Partner", on_delete=models.PROTECT, related_name="sales_orders")
    number = models.CharField(max_length=40, blank=True)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    subtotal = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    invoice = models.ForeignKey(
        "invoicing.SalesInvoice", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_orders"
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.number or f"SO#{self.pk}"


class SalesOrderLine(TimeStampedModel):
    order = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "core.Product", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_order_lines"
    )
    batch = models.ForeignKey(
        "inventory.Batch", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_order_lines"
    )
    description = models.CharField(max_length=200, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_code = models.ForeignKey(
        "core.TaxCode", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_order_lines"
    )
    line_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.order} - {self.description}"
