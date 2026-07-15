"""Tugas Celery terjadwal (dipicu Celery beat; lihat CELERY_BEAT_SCHEDULE).

Membungkus management command agar bisa dijadwalkan lewat Celery worker + beat.
"""
from celery import shared_task
from django.core.management import call_command


@shared_task
def notify_expiring_batches(days=90):
    """Kirim notifikasi batch mendekati/melewati kedaluwarsa (alarm ED/BPOM)."""
    call_command("notify_expiring_batches", days=days)
    return f"notify_expiring_batches(days={days}) selesai"


@shared_task
def prune_notification_logs(days=90):
    """Hapus log notifikasi lebih lama dari N hari."""
    call_command("prune_notification_logs", days=days)
    return f"prune_notification_logs(days={days}) selesai"
