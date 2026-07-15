from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.mixins import AuditLogMixin
from apps.core.models import Company

from .models import Batch, StockMove, StockOpname, Warehouse
from .serializers import (
    BatchSerializer,
    StockMoveSerializer,
    StockOpnameSerializer,
    WarehouseSerializer,
)
from .services import batch_on_hand, next_opname_number, post_stock_opname

ZERO = Decimal("0")


def _company_id(request):
    cid = request.query_params.get("company")
    if cid:
        return cid
    company = Company.objects.first()
    return company.id if company else None


class WarehouseViewSet(viewsets.ModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
    search_fields = ["code", "name"]
    filterset_fields = ["company", "is_active"]


class BatchViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = Batch.objects.select_related("product", "warehouse", "supplier").all()
    serializer_class = BatchSerializer
    search_fields = ["batch_number", "product__name", "source_reference", "supplier__name"]
    filterset_fields = ["company", "product", "warehouse", "supplier", "qc_status"]

    def destroy(self, request, *args, **kwargs):
        # Batch yang sudah dipakai (punya mutasi stok) tak boleh dihapus — akan
        # mengosongkan kolom Batch/ED pada dokumen & laporan BPOM yang sudah difinalkan.
        batch = self.get_object()
        if batch.stock_moves.exists():
            return Response(
                {"detail": "Batch sudah dipakai pada mutasi stok/dokumen — tidak dapat dihapus."},
                status=400,
            )
        return super().destroy(request, *args, **kwargs)


class StockMoveViewSet(viewsets.ModelViewSet):
    queryset = StockMove.objects.select_related("product", "warehouse", "batch").all()
    serializer_class = StockMoveSerializer
    search_fields = ["reference", "note", "product__name"]
    filterset_fields = ["company", "product", "warehouse", "move_type", "batch"]


class StockOnHandView(APIView):
    """Stok on-hand per (produk, gudang) = sum(masuk) - sum(keluar)."""

    def get(self, request):
        filters = {"company_id": _company_id(request)}
        warehouse = request.query_params.get("warehouse")
        product = request.query_params.get("product")
        if warehouse:
            filters["warehouse"] = warehouse
        if product:
            filters["product"] = product

        agg = (
            StockMove.objects.filter(**filters)
            .values("product", "product__name", "warehouse", "warehouse__name", "move_type")
            .annotate(q=Sum("quantity"))
        )

        net = defaultdict(lambda: ZERO)
        meta = {}
        for row in agg:
            key = (row["product"], row["warehouse"])
            meta[key] = (row["product__name"], row["warehouse__name"])
            qty = row["q"] or ZERO
            if row["move_type"] == StockMove.MoveType.IN:
                net[key] += qty
            else:
                net[key] -= qty

        rows = []
        for key, qty in net.items():
            if qty == ZERO:
                continue
            product_id, warehouse_id = key
            product_name, warehouse_name = meta[key]
            rows.append({
                "product_id": product_id,
                "product": product_name,
                "warehouse_id": warehouse_id,
                "warehouse": warehouse_name,
                "quantity": qty,
            })

        rows.sort(key=lambda r: (r["product"] or "", r["warehouse"] or ""))
        return Response({"rows": rows})


class BatchStockView(APIView):
    """Sisa stok per batch (untuk memilih batch saat retur & memantau ED)."""

    def get(self, request):
        company_id = _company_id(request)
        product = request.query_params.get("product")
        qs = Batch.objects.filter(company_id=company_id).select_related("product", "supplier")
        if product:
            qs = qs.filter(product=product)
        rows = []
        for b in qs:
            oh = batch_on_hand(b)
            rows.append({
                "id": b.id,
                "batch_number": b.batch_number,
                "product_id": b.product_id,
                "product": b.product.name,
                "expiry_date": b.expiry_date,
                "qc_status": b.qc_status,
                "supplier_id": b.supplier_id,
                "supplier": b.supplier.name if b.supplier else None,
                "on_hand": oh,
            })
        rows = [r for r in rows if r["on_hand"] != ZERO or request.query_params.get("all")]
        rows.sort(key=lambda r: (r["product"] or "", str(r["expiry_date"] or "")))
        return Response({"rows": rows})


class ExpiringBatchView(APIView):
    """Batch yang akan/sudah kedaluwarsa dalam `days` hari (default 90) dan masih ada stok."""

    def get(self, request):
        company_id = _company_id(request)
        try:
            days = int(request.query_params.get("days", 90))
        except ValueError:
            days = 90
        today = date.today()
        cutoff = today + timedelta(days=days)
        qs = (
            Batch.objects.filter(company_id=company_id, expiry_date__isnull=False, expiry_date__lte=cutoff)
            .select_related("product", "supplier")
            .order_by("expiry_date")
        )
        rows = []
        for b in qs:
            oh = batch_on_hand(b)
            if oh <= ZERO:
                continue
            rows.append({
                "id": b.id,
                "batch_number": b.batch_number,
                "product": b.product.name,
                "expiry_date": b.expiry_date,
                "days_left": (b.expiry_date - today).days,
                "expired": b.expiry_date < today,
                "on_hand": oh,
                "supplier": b.supplier.name if b.supplier else None,
                "qc_status": b.qc_status,
            })
        return Response({"rows": rows})


class StockOpnameViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = StockOpname.objects.select_related("warehouse").prefetch_related(
        "lines", "lines__product", "lines__batch"
    ).all()
    serializer_class = StockOpnameSerializer
    search_fields = ["number", "note", "warehouse__name"]
    filterset_fields = ["company", "warehouse", "status"]

    def destroy(self, request, *args, **kwargs):
        opname = self.get_object()
        if opname.status != StockOpname.Status.DRAFT:
            return Response({"detail": "Hanya opname draft yang dapat dihapus."}, status=400)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="generate-lines")
    def generate_lines(self, request, pk=None):
        """Isi baris opname dari stok sistem saat ini (per produk di gudang)."""
        opname = self.get_object()
        if opname.status != StockOpname.Status.DRAFT:
            return Response({"detail": "Hanya opname draft yang dapat diisi ulang."}, status=400)
        agg = (
            StockMove.objects.filter(company=opname.company, warehouse=opname.warehouse)
            .values("product", "move_type")
            .annotate(q=Sum("quantity"))
        )
        net = defaultdict(lambda: ZERO)
        for row in agg:
            q = row["q"] or ZERO
            net[row["product"]] += q if row["move_type"] == StockMove.MoveType.IN else -q
        opname.lines.all().delete()
        from .models import StockOpnameLine
        for product_id, qty in net.items():
            if qty == ZERO:
                continue
            StockOpnameLine.objects.create(
                opname=opname, product_id=product_id, system_qty=qty, counted_qty=qty,
            )
        return Response(self.get_serializer(opname).data)

    @action(detail=True, methods=["post"], url_path="post")
    @transaction.atomic
    def post_doc(self, request, pk=None):
        # Kunci baris agar dua permintaan posting bersamaan tak menggandakan penyesuaian.
        opname = StockOpname.objects.select_for_update().get(pk=self.get_object().pk)
        if opname.status != StockOpname.Status.DRAFT:
            return Response({"detail": "Hanya opname draft yang dapat diposting."}, status=400)
        if not opname.lines.exists():
            return Response({"detail": "Opname belum memiliki baris."}, status=400)
        if not opname.number:
            opname.number = next_opname_number(opname)
        n = post_stock_opname(opname)
        opname.status = StockOpname.Status.POSTED
        opname.save()
        self._audit("post", opname, {"number": opname.number, "adjustments": n})
        from apps.notifications.dispatcher import dispatch
        dispatch("stock_opname_posted", f"Stok opname {opname.number} diposting",
                 f"Gudang {opname.warehouse.name} — {n} penyesuaian", company=opname.company)
        return Response(self.get_serializer(opname).data)
