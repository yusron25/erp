"""Kelayakan pemasok: hanya vendor dengan dokumen lengkap & masih berlaku yang boleh dipakai."""
from datetime import date

from django.conf import settings
from rest_framework.exceptions import ValidationError

# Dokumen wajib untuk pemasok (perusahaan distribusi farmasi) — dapat dikonfigurasi
# via settings.REQUIRED_VENDOR_DOCS (env REQUIRED_VENDOR_DOCS).
REQUIRED_DOCS = list(getattr(settings, "REQUIRED_VENDOR_DOCS", ["NPWP", "NIB", "PKP", "CDOB"]))
DOC_LABEL = {
    "NPWP": "NPWP", "NIB": "NIB/Izin Usaha", "PKP": "Pengukuhan PKP",
    "CDOB": "Sertifikat CDOB", "IZIN_PBF": "Izin PBF", "LAINNYA": "Lainnya",
}


def _valid(doc, today):
    return doc.expiry_date is None or doc.expiry_date >= today


def vendor_compliance(vendor):
    today = date.today()
    docs = list(vendor.vendor_documents.all())
    present = {d.doc_type for d in docs}
    # Hanya dokumen WAJIB yang menentukan kepatuhan.
    missing = [t for t in REQUIRED_DOCS if t not in present]
    # Wajib tapi semua salinannya kedaluwarsa (tak ada satu pun yang masih berlaku).
    expired = [
        t for t in REQUIRED_DOCS
        if t in present and not any(d.doc_type == t and _valid(d, today) for d in docs)
    ]
    compliant = (not missing) and (not expired)
    reasons = []
    if missing:
        reasons.append("dokumen wajib belum ada: " + ", ".join(DOC_LABEL.get(t, t) for t in missing))
    if expired:
        reasons.append("dokumen kedaluwarsa: " + ", ".join(DOC_LABEL.get(t, t) for t in expired))
    return {"compliant": compliant, "missing": missing, "expired": expired, "reasons": reasons}


def ensure_vendor_compliant(vendor):
    c = vendor_compliance(vendor)
    if not c["compliant"]:
        raise ValidationError({
            "detail": f"Pemasok '{vendor.name}' tidak memenuhi syarat dokumen: " + "; ".join(c["reasons"]) + ".",
            "vendor_noncompliant": True,
        })
