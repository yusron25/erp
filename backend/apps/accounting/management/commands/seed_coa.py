from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounting.models import Account
from apps.core.models import Company

# Representative Indonesian Chart of Accounts.
# (code, name, account_type, is_group)
COA = [
    ("1-0000", "ASET", "asset", True),
    ("1-1110", "Kas", "asset", False),
    ("1-1120", "Bank", "asset", False),
    ("1-1210", "Piutang Usaha", "asset", False),
    ("1-1220", "Piutang Karyawan", "asset", False),
    ("1-1310", "Persediaan", "asset", False),
    ("1-1500", "Uang Muka PPN Masukan", "asset", False),
    ("1-2100", "Kendaraan", "asset", False),
    ("1-2110", "Akumulasi Penyusutan Kendaraan", "asset", False),
    ("1-2200", "Peralatan", "asset", False),
    ("2-0000", "LIABILITAS", "liability", True),
    ("2-1110", "Hutang Usaha", "liability", False),
    ("2-1210", "Hutang PPN Keluaran", "liability", False),
    ("2-1220", "Hutang PPh", "liability", False),
    ("2-1230", "Hutang Gaji", "liability", False),
    ("3-0000", "EKUITAS", "equity", True),
    ("3-1100", "Modal", "equity", False),
    ("3-2100", "Laba Ditahan", "equity", False),
    ("4-0000", "PENDAPATAN", "income", True),
    ("4-1100", "Pendapatan Penjualan", "income", False),
    ("4-1200", "Pendapatan Jasa", "income", False),
    ("4-9000", "Pendapatan Lain-lain", "income", False),
    ("5-0000", "HARGA POKOK PENJUALAN", "expense", True),
    ("5-1100", "Harga Pokok Penjualan", "expense", False),
    ("6-0000", "BEBAN OPERASIONAL", "expense", True),
    ("6-1100", "Beban Gaji", "expense", False),
    ("6-1200", "Beban Kendaraan/Fleet", "expense", False),
    ("6-1300", "Beban BBM", "expense", False),
    ("6-1400", "Beban Operasional", "expense", False),
    ("6-1500", "Beban Penyusutan", "expense", False),
    ("6-1600", "Beban Pajak", "expense", False),
]


class Command(BaseCommand):
    help = "Seed a representative Indonesian Chart of Accounts for the first Company."

    @transaction.atomic
    def handle(self, *args, **options):
        company = Company.objects.first()
        if company is None:
            self.stdout.write(
                self.style.WARNING(
                    "No Company found. Please run `seed_initial` first to create a Company."
                )
            )
            return

        created_count = 0
        for code, name, account_type, is_group in COA:
            _, created = Account.objects.get_or_create(
                company=company,
                code=code,
                defaults={
                    "name": name,
                    "account_type": account_type,
                    "is_group": is_group,
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Chart of Accounts seeded for '{company.name}': "
                f"{created_count} created, {len(COA) - created_count} already existed "
                f"({len(COA)} total)."
            )
        )
