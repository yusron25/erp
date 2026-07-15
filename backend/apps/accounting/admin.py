from django.contrib import admin

from .models import Account, BankAccount, JournalEntry, JournalLine, Reconciliation


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "account_type", "is_group", "is_active", "company"]


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ["number", "date", "reference", "is_posted", "company"]


@admin.register(JournalLine)
class JournalLineAdmin(admin.ModelAdmin):
    list_display = ["entry", "account", "debit", "credit"]


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ["name", "bank_name", "account_number", "currency", "company"]


@admin.register(Reconciliation)
class ReconciliationAdmin(admin.ModelAdmin):
    list_display = ["bank_account", "statement_date", "statement_balance", "is_done", "company"]
