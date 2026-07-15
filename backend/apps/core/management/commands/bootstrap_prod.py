"""Bootstrap database produksi dalam satu langkah (idempoten).

    python manage.py bootstrap_prod

Menjalankan berurutan:
  1. migrate                — buat/perbarui skema
  2. seed_coa               — Bagan Akun (Chart of Accounts)
  3. seed_initial           — perusahaan default, admin, satuan, kode pajak
  4. seed_bpom_regions      — master 514 Kota/Kabupaten BPOM

Aman dijalankan ulang (semua seed pakai get_or_create/update_or_create).
JANGAN jalankan skrip demo/seed dummy di produksi.
"""
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Bootstrap DB produksi: migrate + seed bagan akun, data awal, master KotaKab BPOM."

    def add_arguments(self, parser):
        parser.add_argument("--skip-migrate", action="store_true", help="Lewati langkah migrate.")

    def handle(self, *args, **options):
        steps = []
        if not options["skip_migrate"]:
            steps.append(("migrate", {"interactive": False}))
        steps += [
            ("seed_coa", {}),
            ("seed_initial", {}),
            ("seed_bpom_regions", {}),
        ]
        for name, kwargs in steps:
            self.stdout.write(self.style.MIGRATE_HEADING(f"\n>>> {name}"))
            call_command(name, **kwargs)

        self.stdout.write(self.style.SUCCESS("\nBootstrap produksi selesai."))
        self.stdout.write(self.style.WARNING(
            "  Langkah lanjut WAJIB sebelum go-live:\n"
            "   1. Ganti password admin (jangan biarkan 'admin123').\n"
            "   2. Aktifkan 2FA untuk admin & tim keuangan.\n"
            "   3. Isi master data ASLI: profil perusahaan+NPWP, produk (+Kode Obat Jadi/OOT),\n"
            "      mitra (+Kota/Kab), gudang, saldo/stok awal.\n"
            "   4. Pastikan DJANGO_SECRET_KEY & USE_HTTPS=True sudah di-set di .env.\n"
            "   5. Jadwalkan backup DB + tugas terjadwal (lihat docs/DEPLOYMENT.md).\n"
        ))
