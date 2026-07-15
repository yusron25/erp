from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views
from .dashboard import DashboardSummaryView
from .twofa import (
    TwoFactorDisableView,
    TwoFactorSetupView,
    TwoFactorStatusView,
    TwoFactorVerifyView,
)

router = DefaultRouter()
router.register("users", views.UserViewSet)
router.register("companies", views.CompanyViewSet)
router.register("fiscal-years", views.FiscalYearViewSet)
router.register("periods", views.PeriodViewSet)
router.register("partners", views.PartnerViewSet)
router.register("units", views.UnitOfMeasureViewSet)
router.register("products", views.ProductViewSet)
router.register("tax-codes", views.TaxCodeViewSet)
router.register("regions", views.RegionViewSet)
router.register("product-prices", views.ProductPriceViewSet)
router.register("customer-prices", views.CustomerProductPriceViewSet)
router.register("audit-logs", views.AuditLogViewSet)

urlpatterns = [
    path("auth/me/", views.MeView.as_view(), name="me"),
    path("auth/2fa/setup/", TwoFactorSetupView.as_view(), name="2fa-setup"),
    path("auth/2fa/verify/", TwoFactorVerifyView.as_view(), name="2fa-verify"),
    path("auth/2fa/disable/", TwoFactorDisableView.as_view(), name="2fa-disable"),
    path("auth/2fa/status/", TwoFactorStatusView.as_view(), name="2fa-status"),
    path("dashboard/summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("price-book/", views.PriceBookView.as_view(), name="price-book"),
    path("", include(router.urls)),
]
