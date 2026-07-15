from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import (
    TokenBlacklistView,
    TokenRefreshView,
)

from apps.core.twofa import TwoFactorTokenObtainPairView

urlpatterns = [
    path("admin/", admin.site.urls),
    # --- Auth (JWT + 2FA) ---
    path("api/v1/auth/login/", TwoFactorTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/v1/auth/logout/", TokenBlacklistView.as_view(), name="token_blacklist"),
    # --- Modul ---
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/accounting/", include("apps.accounting.urls")),
    path("api/v1/invoicing/", include("apps.invoicing.urls")),
    path("api/v1/purchasing/", include("apps.purchasing.urls")),
    path("api/v1/sales/", include("apps.sales.urls")),
    path("api/v1/inventory/", include("apps.inventory.urls")),
    path("api/v1/tax/", include("apps.tax.urls")),
    path("api/v1/fleet/", include("apps.fleet.urls")),
    path("api/v1/employee/", include("apps.employee.urls")),
    path("api/v1/reports/", include("apps.reporting.urls")),
    path("api/v1/returns/", include("apps.returns.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/bpom/", include("apps.bpom.urls")),
    # --- API docs ---
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
