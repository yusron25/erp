"""
Layanan akuntansi yang dipakai modul lain untuk memposting jurnal.

Modul Invoicing/Purchasing/Fleet/Employee TIDAK membuat JournalEntry langsung —
mereka memanggil `create_posted_journal()` di sini. Ini menjaga Accounting sebagai
satu-satunya sumber kebenaran buku besar.
"""
from decimal import Decimal

from django.utils import timezone

from .models import Account, JournalEntry, JournalLine

ZERO = Decimal("0")


def get_account(company, code=None, account_type=None, name_contains=None):
    """Resolusi akun secara bertahap: kode → nama mengandung → tipe. Akun non-grup & aktif."""
    qs = Account.objects.filter(company=company, is_group=False, is_active=True)
    if code:
        acc = qs.filter(code=code).first()
        if acc:
            return acc
    if name_contains:
        acc = qs.filter(name__icontains=name_contains).first()
        if acc:
            return acc
    if account_type:
        acc = qs.filter(account_type=account_type).first()
        if acc:
            return acc
    return None


def require_account(company, label, **kwargs):
    acc = get_account(company, **kwargs)
    if acc is None:
        raise ValueError(f"Akun '{label}' tidak ditemukan di Bagan Akun. Jalankan seed_coa atau buat akunnya.")
    return acc


def next_journal_number(company, date):
    prefix = f"JV/{date.year}/"
    count = JournalEntry.objects.filter(company=company, number__startswith=prefix).count()
    return f"{prefix}{count + 1:04d}"


def create_posted_journal(company, date, description, lines, *, source_module="", source_id="", reference=""):
    """
    Buat JournalEntry terposting dari daftar baris.
    `lines`: list dict {account, debit, credit, partner?, description?}.
    Baris dengan debit=credit=0 dilewati. Mengembalikan JournalEntry.

    Menolak jurnal yang tidak seimbang (Σdebit != Σkredit) — pengaman agar tak ada
    entri tak seimbang yang lolos ke buku besar (mis. akun pajak tak ditemukan).
    """
    total_debit = sum((ln.get("debit") or ZERO) for ln in lines)
    total_credit = sum((ln.get("credit") or ZERO) for ln in lines)
    if abs(total_debit - total_credit) > Decimal("0.01"):
        raise ValueError(
            f"Jurnal tidak seimbang: debit {total_debit} vs kredit {total_credit} "
            f"({description}). Periksa akun/pemetaan pajak."
        )

    entry = JournalEntry.objects.create(
        company=company,
        date=date,
        description=description,
        source_module=source_module,
        source_id=str(source_id),
        reference=reference,
        is_posted=True,
        posted_at=timezone.now(),
    )
    entry.number = next_journal_number(company, date)
    entry.save(update_fields=["number"])
    for ln in lines:
        if (ln.get("debit") or ZERO) == ZERO and (ln.get("credit") or ZERO) == ZERO:
            continue
        JournalLine.objects.create(entry=entry, **ln)
    return entry
