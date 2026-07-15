from apps.accounting.services import ZERO, create_posted_journal, require_account


def post_reimbursement(reimb):
    """Posting reimbursement: Dr Beban Operasional; Cr Kas/Bank."""
    company = reimb.company
    beban = require_account(company, "Beban Operasional", code="6-1400", name_contains="Operasional", account_type="expense")
    kas = require_account(company, "Kas/Bank", code="1-1120", account_type="asset")
    name = reimb.employee.name
    lines = [
        {"account": beban, "debit": reimb.amount, "credit": ZERO, "description": f"Reimbursement {name}: {reimb.description}"[:200]},
        {"account": kas, "debit": ZERO, "credit": reimb.amount, "description": f"Pembayaran reimbursement {name}"[:200]},
    ]
    return create_posted_journal(
        company, reimb.date, f"Reimbursement {name}", lines,
        source_module="employee", source_id=reimb.pk,
    )
