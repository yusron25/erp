"""
Seed data awal: perusahaan default, user admin, satuan, dan kode pajak Indonesia.

Jalankan setelah migrate:
    python manage.py seed_initial

COA (Chart of Accounts) di-seed terpisah lewat:
    python manage.py seed_coa
"""
import os
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Company, FiscalYear, Period, TaxCode, UnitOfMeasure

User = get_user_model()


class Command(BaseCommand):
    help = "Membuat data awal (perusahaan, admin, UoM, kode pajak)."

    @transaction.atomic
    def handle(self, *args, **options):
        company, created = Company.objects.get_or_create(
            name="Perusahaan Demo",
            defaults={
                "legal_name": "PT Perusahaan Demo",
                "currency": "IDR",
                "npwp": "00.000.000.0-000.000",
            },
        )
        self.stdout.write(self.style.SUCCESS(f"{'Dibuat' if created else 'Ada'}: {company}"))

        # User admin
        username = os.environ.get("ADMIN_USERNAME", "admin")
        password = os.environ.get("ADMIN_PASSWORD", "admin123")
        if not User.objects.filter(username=username).exists():
            User.objects.create_superuser(
                username=username,
                email=os.environ.get("ADMIN_EMAIL", "admin@example.com"),
                password=password,
                role=User.Role.ADMIN,
            )
            self.stdout.write(self.style.SUCCESS(f"Admin dibuat: {username} / {password}"))
        else:
            self.stdout.write("Admin sudah ada.")

        if password == "admin123":
            self.stdout.write(self.style.WARNING(
                "\n  !! PERINGATAN KEAMANAN: password admin masih default 'admin123'.\n"
                "     Segera ganti (set ADMIN_PASSWORD di .env, atau ubah lewat menu Pengguna) sebelum go-live.\n"
            ))

        # Tahun fiskal + periode bulanan tahun berjalan
        year = date.today().year
        fy, _ = FiscalYear.objects.get_or_create(
            company=company,
            year=year,
            defaults={"start_date": date(year, 1, 1), "end_date": date(year, 12, 31)},
        )
        for month in range(1, 13):
            start = date(year, month, 1)
            end_day = 31
            while True:
                try:
                    end = date(year, month, end_day)
                    break
                except ValueError:
                    end_day -= 1
            Period.objects.get_or_create(
                fiscal_year=fy,
                name=f"{year}-{month:02d}",
                defaults={"start_date": start, "end_date": end},
            )

        # Satuan umum
        for code, name in [("PCS", "Pieces"), ("UNIT", "Unit"), ("LTR", "Liter"),
                           ("KG", "Kilogram"), ("JAM", "Jam"), ("BLN", "Bulan")]:
            UnitOfMeasure.objects.get_or_create(company=company, code=code, defaults={"name": name})

        # Kode pajak Indonesia
        tax_codes = [
            ("PPN-OUT-11", "PPN Keluaran 11%", TaxCode.TaxType.PPN, TaxCode.Nature.OUTPUT, Decimal("11.00")),
            ("PPN-OUT-12", "PPN Keluaran 12%", TaxCode.TaxType.PPN, TaxCode.Nature.OUTPUT, Decimal("12.00")),
            ("PPN-IN-11", "PPN Masukan 11%", TaxCode.TaxType.PPN, TaxCode.Nature.INPUT, Decimal("11.00")),
            ("PPN-IN-12", "PPN Masukan 12%", TaxCode.TaxType.PPN, TaxCode.Nature.INPUT, Decimal("12.00")),
            ("PPH23-2", "PPh 23 Jasa 2%", TaxCode.TaxType.PPH, TaxCode.Nature.WITHHOLDING, Decimal("2.00")),
            ("PPH21", "PPh 21 Karyawan", TaxCode.TaxType.PPH, TaxCode.Nature.WITHHOLDING, Decimal("0.00")),
        ]
        for code, name, ttype, nature, rate in tax_codes:
            TaxCode.objects.get_or_create(
                company=company, code=code,
                defaults={"name": name, "tax_type": ttype, "nature": nature, "rate": rate},
            )

        self.stdout.write(self.style.SUCCESS("Seed data awal selesai."))
