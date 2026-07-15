from apps.accounting.services import ZERO, create_posted_journal, require_account


def post_maintenance(record):
    """Posting biaya servis: Dr Beban Kendaraan/Fleet; Cr Kas/Bank."""
    company = record.company
    beban = require_account(company, "Beban Kendaraan/Fleet", code="6-1200", name_contains="Kendaraan", account_type="expense")
    kas = require_account(company, "Kas/Bank", code="1-1120", account_type="asset")
    lines = [
        {"account": beban, "debit": record.cost, "credit": ZERO, "partner": record.vendor, "description": record.description or "Servis kendaraan"},
        {"account": kas, "debit": ZERO, "credit": record.cost, "partner": record.vendor, "description": "Pembayaran servis"},
    ]
    return create_posted_journal(
        company, record.date, f"Servis {record.vehicle.plate_number}", lines,
        source_module="fleet", source_id=record.pk,
    )
