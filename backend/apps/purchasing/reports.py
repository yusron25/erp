import csv
from datetime import date
from decimal import Decimal

from django.db.models import Sum
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Company

from .models import VendorBill

ZERO = Decimal("0")
BUCKETS = ["current", "d1_30", "d31_60", "d61_90", "d90_plus"]


def _company_id(request):
    cid = request.query_params.get("company")
    if cid:
        return cid
    company = Company.objects.first()
    return company.id if company else None


def _bucket(days):
    if days <= 0:
        return "current"
    if days <= 30:
        return "d1_30"
    if days <= 60:
        return "d31_60"
    if days <= 90:
        return "d61_90"
    return "d90_plus"


class APAgingView(APIView):
    """Umur hutang: tagihan terposting (belum lunas), dikelompokkan per bucket umur."""

    def get(self, request):
        as_of = parse_date(request.query_params.get("as_of") or "") or date.today()
        bills = (
            VendorBill.objects.filter(
                company_id=_company_id(request), status=VendorBill.Status.POSTED
            )
            .select_related("partner")
            .order_by("due_date", "date")
        )
        rows = []
        buckets = {b: ZERO for b in BUCKETS}
        total = ZERO
        for bill in bills:
            due = bill.due_date or bill.date
            days = (as_of - due).days
            b = _bucket(days)
            rows.append({
                "id": bill.id,
                "number": bill.number,
                "partner": bill.partner.name,
                "date": bill.date,
                "due_date": bill.due_date,
                "days_overdue": max(days, 0),
                "total": bill.total,
                "bucket": b,
            })
            buckets[b] += bill.total
            total += bill.total
        return Response({"as_of": as_of, "rows": rows, "buckets": buckets, "total": total})


MONTH_ID = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
            "Juli", "Agustus", "September", "Oktober", "November", "Desember"]


class PurchasePeriodicView(APIView):
    """Laporan pembelian per bulan atau per triwulan (kuartal) untuk tim purchasing.

    Query: ?granularity=month|quarter & ?year=YYYY & ?export=csv
    Sumber: tagihan pembelian terposting/lunas."""

    def get(self, request):
        company_id = _company_id(request)
        granularity = request.query_params.get("granularity", "month")
        try:
            year = int(request.query_params.get("year") or date.today().year)
        except ValueError:
            year = date.today().year

        bills = (
            VendorBill.objects.filter(
                company_id=company_id,
                status__in=[VendorBill.Status.POSTED, VendorBill.Status.PAID],
                date__year=year,
            )
            .select_related("partner")
        )

        n = 12 if granularity == "month" else 4
        agg = {i: {"subtotal": ZERO, "tax": ZERO, "total": ZERO, "count": 0} for i in range(1, n + 1)}
        for bill in bills:
            m = bill.date.month
            key = m if granularity == "month" else ((m - 1) // 3 + 1)
            a = agg[key]
            a["subtotal"] += bill.subtotal
            a["tax"] += bill.tax_total
            a["total"] += bill.total
            a["count"] += 1

        rows = []
        for i in range(1, n + 1):
            label = MONTH_ID[i] if granularity == "month" else f"Triwulan {i}"
            a = agg[i]
            rows.append({
                "period": i, "label": label,
                "subtotal": a["subtotal"], "tax": a["tax"], "total": a["total"], "count": a["count"],
            })

        totals = {
            "subtotal": sum((r["subtotal"] for r in rows), ZERO),
            "tax": sum((r["tax"] for r in rows), ZERO),
            "total": sum((r["total"] for r in rows), ZERO),
            "count": sum(r["count"] for r in rows),
        }

        if request.query_params.get("export") == "csv":
            resp = HttpResponse(content_type="text/csv")
            resp["Content-Disposition"] = f'attachment; filename="pembelian-{granularity}-{year}.csv"'
            w = csv.writer(resp)
            w.writerow(["Periode", "Jumlah Tagihan", "Subtotal", "PPN", "Total"])
            for r in rows:
                w.writerow([r["label"], r["count"], r["subtotal"], r["tax"], r["total"]])
            w.writerow(["TOTAL", totals["count"], totals["subtotal"], totals["tax"], totals["total"]])
            return resp

        return Response({"granularity": granularity, "year": year, "rows": rows, "totals": totals})


class PurchaseConversionView(APIView):
    """Dashboard purchasing: barang yang sudah menjadi UANG (terjual & terbayar),
    yang masih PIUTANG (terjual belum dibayar), dan yang BELUM TERJUAL (stok).

    Per produk: nilai beli, nilai jual (paid/piutang), dan nilai stok tersisa."""

    def get(self, request):
        from apps.inventory.models import StockMove
        from apps.invoicing.models import SalesInvoice, SalesInvoiceLine
        from .models import VendorBillLine

        company_id = _company_id(request)

        # Pembelian per produk (terposting/lunas).
        purchased = {}
        for row in (
            VendorBillLine.objects.filter(
                bill__company_id=company_id,
                bill__status__in=[VendorBill.Status.POSTED, VendorBill.Status.PAID],
                product__isnull=False,
            )
            .values("product", "product__name")
            .annotate(qty=Sum("quantity"), val=Sum("line_total"))
        ):
            purchased[row["product"]] = {
                "name": row["product__name"], "qty": row["qty"] or ZERO, "val": row["val"] or ZERO,
            }

        # Penjualan per produk, dipisah lunas (uang) vs terposting belum bayar (piutang).
        sold_paid, sold_recv = {}, {}
        for row in (
            SalesInvoiceLine.objects.filter(
                invoice__company_id=company_id,
                invoice__status=SalesInvoice.Status.PAID,
                product__isnull=False,
            )
            .values("product")
            .annotate(qty=Sum("quantity"), val=Sum("line_total"))
        ):
            sold_paid[row["product"]] = {"qty": row["qty"] or ZERO, "val": row["val"] or ZERO}
        for row in (
            SalesInvoiceLine.objects.filter(
                invoice__company_id=company_id,
                invoice__status=SalesInvoice.Status.POSTED,
                product__isnull=False,
            )
            .values("product")
            .annotate(qty=Sum("quantity"), val=Sum("line_total"))
        ):
            sold_recv[row["product"]] = {"qty": row["qty"] or ZERO, "val": row["val"] or ZERO}

        # Stok on-hand per produk (semua gudang).
        onhand = {}
        for row in (
            StockMove.objects.filter(company_id=company_id, product__isnull=False)
            .values("product", "move_type")
            .annotate(q=Sum("quantity"))
        ):
            cur = onhand.setdefault(row["product"], ZERO)
            q = row["q"] or ZERO
            onhand[row["product"]] = cur + (q if row["move_type"] == StockMove.MoveType.IN else -q)

        # Dasar penilaian stok: 'avg' (rata-rata beli, fallback harga beli master) atau 'purchase' (selalu harga beli master).
        basis = request.query_params.get("basis", "avg")
        product_ids = set(purchased) | set(sold_paid) | set(sold_recv) | set(onhand)
        rows = []
        tot = {"purchased": ZERO, "money": ZERO, "receivable": ZERO, "stock_value": ZERO}
        from apps.core.models import Product
        prods = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
        for pid in product_ids:
            p = purchased.get(pid, {})
            pv = p.get("val", ZERO)
            pq = p.get("qty", ZERO)
            master_cost = getattr(prods.get(pid), "purchase_price", ZERO) or ZERO
            if basis == "purchase":
                unit_cost = master_cost
            else:  # avg dgn fallback ke harga beli master bila belum ada pembelian
                unit_cost = (pv / pq) if pq else master_cost
            oh = onhand.get(pid, ZERO)
            stock_value = (oh * unit_cost) if oh > 0 else ZERO
            money = sold_paid.get(pid, {}).get("val", ZERO)
            receivable = sold_recv.get(pid, {}).get("val", ZERO)
            rows.append({
                "product_id": pid,
                "product": p.get("name") or getattr(prods.get(pid), "name", None) or f"#{pid}",
                "purchased_qty": pq, "purchased_value": pv,
                "money_value": money,
                "receivable_value": receivable,
                "on_hand": oh, "stock_value": stock_value,
            })
            tot["purchased"] += pv
            tot["money"] += money
            tot["receivable"] += receivable
            tot["stock_value"] += stock_value
        rows.sort(key=lambda r: r["purchased_value"], reverse=True)
        return Response({"rows": rows, "totals": tot})
