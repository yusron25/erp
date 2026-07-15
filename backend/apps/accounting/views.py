from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import AuditLogMixin

from .models import Account, BankAccount, JournalEntry, JournalLine, Reconciliation
from .serializers import (
    AccountSerializer,
    BankAccountSerializer,
    JournalEntrySerializer,
    JournalLineSerializer,
    ReconciliationSerializer,
)
from .services import next_journal_number


class AccountViewSet(viewsets.ModelViewSet):
    queryset = Account.objects.select_related("parent").all()
    serializer_class = AccountSerializer
    search_fields = ["code", "name"]
    filterset_fields = ["company", "account_type", "parent", "is_group", "is_active"]
    write_roles = {"admin", "accountant"}


class JournalEntryViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = JournalEntry.objects.prefetch_related(
        "lines", "lines__account", "lines__partner"
    ).all()
    serializer_class = JournalEntrySerializer
    search_fields = ["number", "reference", "description"]
    filterset_fields = ["company", "period", "source_module", "is_posted"]
    write_roles = {"admin", "accountant"}

    def destroy(self, request, *args, **kwargs):
        entry = self.get_object()
        if entry.is_posted:
            return Response(
                {"detail": "Jurnal terposting tidak dapat dihapus. Batalkan posting dulu."},
                status=400,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="post")
    @transaction.atomic
    def post_entry(self, request, pk=None):
        entry = self.get_object()
        if entry.is_posted:
            return Response({"detail": "Jurnal sudah diposting."}, status=400)
        lines = list(entry.lines.all())
        if len(lines) < 2:
            return Response({"detail": "Jurnal minimal memiliki 2 baris."}, status=400)
        total_debit = sum((ln.debit for ln in lines), Decimal("0"))
        total_credit = sum((ln.credit for ln in lines), Decimal("0"))
        if total_debit != total_credit:
            return Response({"detail": "Jurnal tidak balance."}, status=400)
        if total_debit == 0:
            return Response({"detail": "Nilai jurnal tidak boleh nol."}, status=400)
        entry.is_posted = True
        entry.posted_at = timezone.now()
        if not entry.number:
            entry.number = next_journal_number(entry.company, entry.date)
        entry.save()
        self._audit("post", entry, {"number": entry.number})
        return Response(self.get_serializer(entry).data)

    @action(detail=True, methods=["post"])
    def unpost(self, request, pk=None):
        entry = self.get_object()
        if not entry.is_posted:
            return Response({"detail": "Jurnal belum diposting."}, status=400)
        entry.is_posted = False
        entry.posted_at = None
        entry.save()
        return Response(self.get_serializer(entry).data)


class JournalLineViewSet(viewsets.ReadOnlyModelViewSet):
    # Read-only: baris jurnal hanya dikelola lewat JournalEntry (nested), sehingga
    # kunci immutability entri terposting tidak bisa dilewati lewat endpoint baris.
    queryset = JournalLine.objects.select_related("entry", "account", "partner").all()
    serializer_class = JournalLineSerializer
    search_fields = ["description"]
    filterset_fields = ["entry", "account", "partner"]


class BankAccountViewSet(viewsets.ModelViewSet):
    queryset = BankAccount.objects.all()
    serializer_class = BankAccountSerializer
    search_fields = ["name", "bank_name", "account_number"]
    filterset_fields = ["company", "account", "currency"]
    write_roles = {"admin", "accountant"}


class ReconciliationViewSet(viewsets.ModelViewSet):
    queryset = Reconciliation.objects.all()
    serializer_class = ReconciliationSerializer
    search_fields = ["bank_account__name"]
    filterset_fields = ["company", "bank_account", "is_done"]
    write_roles = {"admin", "accountant"}
