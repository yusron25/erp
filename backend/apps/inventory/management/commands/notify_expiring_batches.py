"""Kirim notifikasi (event 'batch_expiring') untuk batch yang mendekati/melewati ED.

Jalankan berkala (cron / Celery beat), mis. harian:
    python manage.py notify_expiring_batches --days 90
"""
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from apps.core.models import Company
from apps.inventory.models import Batch
from apps.inventory.services import batch_on_hand


class Command(BaseCommand):
    help = "Kirim notifikasi batch yang akan/sudah kedaluwarsa dan masih ada stok."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=90, help="Ambang hari menuju ED (default 90).")

    def handle(self, *args, **options):
        from apps.notifications.dispatcher import dispatch

        days = options["days"]
        today = date.today()
        cutoff = today + timedelta(days=days)
        total = 0
        for company in Company.objects.all():
            batches = (
                Batch.objects.filter(company=company, expiry_date__isnull=False, expiry_date__lte=cutoff)
                .select_related("product")
                .order_by("expiry_date")
            )
            lines = []
            for b in batches:
                if batch_on_hand(b) <= 0:
                    continue
                status = "KEDALUWARSA" if b.expiry_date < today else f"{(b.expiry_date - today).days} hari lagi"
                lines.append(f"- {b.product.name} / {b.batch_number} (ED {b.expiry_date}, {status})")
            if not lines:
                continue
            total += len(lines)
            msg = f"{len(lines)} batch perlu perhatian (ambang {days} hari):\n" + "\n".join(lines[:50])
            # sync=True: dijalankan dari command, tunggu sampai selesai.
            dispatch("batch_expiring", f"Peringatan kedaluwarsa batch — {company.name}", msg, company=company, sync=True)
        self.stdout.write(self.style.SUCCESS(f"Selesai. {total} batch dilaporkan ke channel yang berlangganan."))
