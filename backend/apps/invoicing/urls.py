from django.urls import path
from rest_framework.routers import DefaultRouter

from . import reports
from .views import (
    CreditNoteViewSet,
    CustomerPaymentViewSet,
    InvoiceTemplateViewSet,
    SalesInvoiceLineViewSet,
    SalesInvoiceViewSet,
)

router = DefaultRouter()
router.register("sales-invoices", SalesInvoiceViewSet)
router.register("invoice-lines", SalesInvoiceLineViewSet)
router.register("customer-payments", CustomerPaymentViewSet)
router.register("credit-notes", CreditNoteViewSet)
router.register("invoice-templates", InvoiceTemplateViewSet)

urlpatterns = router.urls + [
    path("reports/ar-aging/", reports.ARAgingView.as_view()),
    path("reports/customer-credit/", reports.CustomerCreditView.as_view()),
]
