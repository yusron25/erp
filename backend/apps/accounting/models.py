from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel


class Account(CompanyOwnedModel):
    class AccountType(models.TextChoices):
        ASSET = "asset", "Asset"
        LIABILITY = "liability", "Liability"
        EQUITY = "equity", "Equity"
        INCOME = "income", "Income"
        EXPENSE = "expense", "Expense"

    code = models.CharField(max_length=20)
    name = models.CharField(max_length=200)
    account_type = models.CharField(max_length=10, choices=AccountType.choices)
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children"
    )
    is_group = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = [("company", "code")]
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class JournalEntry(CompanyOwnedModel):
    number = models.CharField(max_length=40, blank=True)
    date = models.DateField()
    period = models.ForeignKey(
        "core.Period", on_delete=models.SET_NULL, null=True, blank=True, related_name="journal_entries"
    )
    reference = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    source_module = models.CharField(max_length=40, blank=True)
    source_id = models.CharField(max_length=64, blank=True)
    is_posted = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.number or f"JE#{self.pk}"


class JournalLine(TimeStampedModel):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="journal_lines")
    partner = models.ForeignKey(
        "core.Partner", on_delete=models.SET_NULL, null=True, blank=True, related_name="journal_lines"
    )
    description = models.CharField(max_length=200, blank=True)
    debit = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.account} D{self.debit}/C{self.credit}"


class BankAccount(CompanyOwnedModel):
    name = models.CharField(max_length=120)
    account = models.ForeignKey(
        Account, on_delete=models.SET_NULL, null=True, blank=True, related_name="bank_accounts"
    )
    bank_name = models.CharField(max_length=120, blank=True)
    account_number = models.CharField(max_length=60, blank=True)
    currency = models.CharField(max_length=3, default="IDR")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Reconciliation(CompanyOwnedModel):
    bank_account = models.ForeignKey(
        BankAccount, on_delete=models.CASCADE, related_name="reconciliations"
    )
    statement_date = models.DateField()
    statement_balance = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    is_done = models.BooleanField(default=False)

    class Meta:
        ordering = ["-statement_date", "-id"]

    def __str__(self):
        return f"{self.bank_account} @ {self.statement_date}"
