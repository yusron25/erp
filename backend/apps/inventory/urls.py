from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("warehouses", views.WarehouseViewSet)
router.register("batches", views.BatchViewSet)
router.register("stock-moves", views.StockMoveViewSet)
router.register("opnames", views.StockOpnameViewSet)

urlpatterns = router.urls + [
    path("reports/on-hand/", views.StockOnHandView.as_view()),
    path("reports/batch-stock/", views.BatchStockView.as_view()),
    path("reports/expiring/", views.ExpiringBatchView.as_view()),
]
