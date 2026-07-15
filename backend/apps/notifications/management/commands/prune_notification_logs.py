"""Hapus NotificationLog lama agar tabel tidak tumbuh tanpa batas.

Jalankan berkala (mis. cron / Celery beat):
    python manage.py prune_notification_logs --days 90
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.notifications.models import NotificationLog


class Command(BaseCommand):
    help = "Hapus log notifikasi yang lebih lama dari N hari (default 90)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=90, help="Umur maksimum log (hari).")

    def handle(self, *args, **options):
        days = options["days"]
        cutoff = timezone.now() - timedelta(days=days)
        deleted, _ = NotificationLog.objects.filter(created_at__lt=cutoff).delete()
        self.stdout.write(self.style.SUCCESS(f"Menghapus {deleted} log notifikasi lebih lama dari {days} hari."))
