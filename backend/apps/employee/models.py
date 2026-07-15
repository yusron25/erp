from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel


class Department(CompanyOwnedModel):
    code = models.CharField(max_length=20, blank=True)
    name = models.CharField(max_length=120)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Position(CompanyOwnedModel):
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="positions"
    )
    title = models.CharField(max_length=120)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title


class Employee(CompanyOwnedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    employee_number = models.CharField(max_length=30, blank=True)
    name = models.CharField(max_length=200)
    nik = models.CharField("NIK", max_length=20, blank=True)
    npwp = models.CharField("NPWP", max_length=25, blank=True)
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees"
    )
    position = models.ForeignKey(
        Position, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees"
    )
    hire_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    user = models.ForeignKey(
        "core.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="employee_profile"
    )
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class EmployeeDocument(TimeStampedModel):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=60, blank=True)
    number = models.CharField(max_length=60, blank=True)
    expiry_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["expiry_date"]

    def __str__(self):
        return f"{self.employee} - {self.doc_type}"


class Reimbursement(CompanyOwnedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"
        PAID = "paid", "Paid"

    employee = models.ForeignKey(
        Employee, on_delete=models.PROTECT, related_name="reimbursements"
    )
    date = models.DateField()
    description = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    journal_entry = models.ForeignKey(
        "accounting.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reimbursements",
    )

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.employee} - {self.amount}"
