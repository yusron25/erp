from django.db import models

from apps.core.models import CompanyOwnedModel, TimeStampedModel


class Vehicle(CompanyOwnedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        MAINTENANCE = "maintenance", "Maintenance"
        INACTIVE = "inactive", "Inactive"

    code = models.CharField(max_length=30, blank=True)
    plate_number = models.CharField(max_length=20)
    brand = models.CharField(max_length=60, blank=True)
    model = models.CharField(max_length=60, blank=True)
    year = models.PositiveIntegerField(null=True, blank=True)
    vehicle_type = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    assigned_driver = models.ForeignKey(
        "employee.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="vehicles"
    )
    acquisition_cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["plate_number"]

    def __str__(self):
        return self.plate_number


class VehicleDocument(TimeStampedModel):
    class DocType(models.TextChoices):
        STNK = "STNK", "STNK"
        KIR = "KIR", "KIR"
        INSURANCE = "INSURANCE", "Insurance"
        TAX = "TAX", "Tax"

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=10, choices=DocType.choices)
    number = models.CharField(max_length=60, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["expiry_date"]

    def __str__(self):
        return f"{self.vehicle} - {self.doc_type}"


class MaintenanceRecord(CompanyOwnedModel):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="maintenance")
    date = models.DateField()
    description = models.CharField(max_length=200, blank=True)
    cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    vendor = models.ForeignKey(
        "core.Partner", on_delete=models.SET_NULL, null=True, blank=True, related_name="maintenance_records"
    )
    journal_entry = models.ForeignKey(
        "accounting.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="maintenance_records",
    )

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.vehicle} - {self.date}"


class FuelLog(TimeStampedModel):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="fuel_logs")
    date = models.DateField()
    liters = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    odometer = models.DecimalField(max_digits=12, decimal_places=1, null=True, blank=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.vehicle} - {self.date}"
