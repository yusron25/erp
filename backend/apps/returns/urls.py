from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("sales-returns", views.SalesReturnViewSet)
router.register("purchase-returns", views.PurchaseReturnViewSet)

urlpatterns = router.urls
