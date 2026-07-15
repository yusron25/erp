from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Company

from .models import Vehicle, VehicleDocument

ZERO = Decimal("0")


def _company_id(request):
    cid = request.query_params.get("company")
    if cid:
        return cid
    company = Company.objects.first()
    return company.id if company else None


class DocumentExpiryView(APIView):
    """Reminder dokumen kendaraan (STNK/KIR/asuransi/pajak) yang kedaluwarsa / akan kedaluwarsa."""

    def get(self, request):
        days = int(request.query_params.get("days", 60))
        today = date.today()
        threshold = today + timedelta(days=days)
        docs = (
            VehicleDocument.objects.filter(
                vehicle__company_id=_company_id(request),
                expiry_date__isnull=False,
                expiry_date__lte=threshold,
            )
            .select_related("vehicle")
            .order_by("expiry_date")
        )
        rows = []
        for d in docs:
            delta = (d.expiry_date - today).days
            rows.append({
                "id": d.id,
                "vehicle": d.vehicle.plate_number,
                "doc_type": d.doc_type,
                "number": d.number,
                "expiry_date": d.expiry_date,
                "days_until": delta,
                "status": "expired" if delta < 0 else "soon",
            })
        return Response({"as_of": today, "days": days, "rows": rows})


class VehicleCostView(APIView):
    """Ringkasan biaya per kendaraan: servis + BBM."""

    def get(self, request):
        vehicles = Vehicle.objects.filter(company_id=_company_id(request)).order_by("plate_number")
        rows = []
        for v in vehicles:
            maintenance = v.maintenance.aggregate(s=Sum("cost"))["s"] or ZERO
            fuel = v.fuel_logs.aggregate(s=Sum("cost"))["s"] or ZERO
            rows.append({
                "id": v.id,
                "plate": v.plate_number,
                "name": f"{v.brand} {v.model}".strip(),
                "maintenance": maintenance,
                "fuel": fuel,
                "total": maintenance + fuel,
            })
        return Response({"rows": rows})
