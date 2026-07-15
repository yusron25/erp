"""Seed master Kota/Kabupaten BPOM (Region) dari data bundel (apps/core/data/bpom_regions.json).

    python manage.py seed_bpom_regions
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.core.models import Region

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "bpom_regions.json"


class Command(BaseCommand):
    help = "Muat/segarkan master Kota/Kabupaten BPOM dari file bundel."

    def handle(self, *args, **options):
        if not DATA_FILE.exists():
            self.stderr.write(self.style.ERROR(f"File data tidak ditemukan: {DATA_FILE}"))
            return
        rows = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        created = updated = 0
        for r in rows:
            obj, was_created = Region.objects.update_or_create(
                code=r["code"],
                defaults={
                    "name": r["name"],
                    "province_code": r["province_code"],
                    "province_name": r["province_name"],
                },
            )
            created += was_created
            updated += not was_created
        self.stdout.write(self.style.SUCCESS(f"Region BPOM: {created} dibuat, {updated} diperbarui (total {len(rows)})."))
