from django.urls import path
from rest_framework.routers import DefaultRouter

from . import reports
from .views import (
    AccountViewSet,
    BankAccountViewSet,
    JournalEntryViewSet,
    JournalLineViewSet,
    ReconciliationViewSet,
)

router = DefaultRouter()
router.register("accounts", AccountViewSet)
router.register("journal-entries", JournalEntryViewSet)
router.register("journal-lines", JournalLineViewSet)
router.register("bank-accounts", BankAccountViewSet)
router.register("reconciliations", ReconciliationViewSet)

urlpatterns = router.urls + [
    path("reports/trial-balance/", reports.TrialBalanceView.as_view()),
    path("reports/general-ledger/", reports.GeneralLedgerView.as_view()),
    path("reports/income-statement/", reports.IncomeStatementView.as_view()),
    path("reports/balance-sheet/", reports.BalanceSheetView.as_view()),
]
