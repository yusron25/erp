"""
Backup database PostgreSQL ke file .sql via pg_dump.

    python manage.py backup_db
    python manage.py backup_db --output-dir D:/backups

Jadwalkan otomatis: Windows Task Scheduler atau cron (lihat README).
"""
import os
import subprocess
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Backup database PostgreSQL ke file .sql menggunakan pg_dump."

    def add_arguments(self, parser):
        parser.add_argument("--output-dir", default=str(Path(settings.BASE_DIR) / "backups"))

    def handle(self, *args, **options):
        db = settings.DATABASES["default"]
        if "postgresql" not in db["ENGINE"]:
            raise CommandError("Perintah ini hanya untuk database PostgreSQL.")

        out_dir = Path(options["output_dir"])
        out_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_file = out_dir / f"erp_{db['NAME']}_{ts}.sql"

        cmd = [
            "pg_dump",
            "-h", db.get("HOST") or "localhost",
            "-p", str(db.get("PORT") or 5432),
            "-U", db["USER"],
            "-d", db["NAME"],
            "-f", str(out_file),
            "--no-owner", "--no-privileges",
        ]
        env = {**os.environ, "PGPASSWORD": db.get("PASSWORD") or ""}
        try:
            subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
        except FileNotFoundError:
            raise CommandError(
                "`pg_dump` tidak ditemukan di PATH. Pasang PostgreSQL client tools "
                "atau tambahkan folder bin PostgreSQL ke PATH."
            )
        except subprocess.CalledProcessError as e:
            raise CommandError(f"pg_dump gagal: {e.stderr.strip()}")

        size = out_file.stat().st_size
        self.stdout.write(self.style.SUCCESS(f"Backup sukses: {out_file} ({size:,} bytes)"))
