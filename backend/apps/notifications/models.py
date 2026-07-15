from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel

# Event yang dapat dilanggan channel. Kosong (semua) = terima semua event.
EVENTS = {
    "sales_invoice_posted": "Faktur penjualan diposting",
    "vendor_bill_posted": "Tagihan pembelian diposting",
    "customer_payment": "Pembayaran pelanggan diterima",
    "sales_return_posted": "Retur penjualan diposting",
    "purchase_return_posted": "Retur pembelian diposting",
    "stock_opname_posted": "Stok opname diposting",
    "batch_expiring": "Batch mendekati/melewati kedaluwarsa",
    "credit_blocked": "Transaksi pelanggan diblokir (kredit)",
}


class NotificationChannel(CompanyOwnedModel):
    class ChannelType(models.TextChoices):
        EMAIL = "email", "Email"
        WEBHOOK = "webhook", "Webhook"
        TELEGRAM = "telegram", "Telegram"

    name = models.CharField(max_length=120)
    channel_type = models.CharField(max_length=10, choices=ChannelType.choices, default=ChannelType.WEBHOOK)
    # Email  : {"recipients": "a@x.com, b@y.com"}
    # Webhook: {"url": "https://..."}
    # Telegram: {"bot_token": "...", "chat_id": "..."}
    config = models.JSONField(default=dict, blank=True)
    # Daftar kunci event; kosong = semua event.
    events = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.channel_type})"

    def subscribes_to(self, event):
        return not self.events or event in self.events


class NotificationLog(TimeStampedModel):
    channel = models.ForeignKey(
        NotificationChannel, on_delete=models.SET_NULL, null=True, blank=True, related_name="logs"
    )
    event = models.CharField(max_length=40, blank=True)
    title = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=10, default="sent")  # sent / failed
    detail = models.CharField(max_length=400, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["-created_at"])]

    def __str__(self):
        return f"{self.event} → {self.status}"
