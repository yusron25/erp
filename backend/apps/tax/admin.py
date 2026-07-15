from django.contrib import admin

from .models import EfakturExport, FakturPajak, TaxPeriod, WithholdingTax


@admin.register(FakturPajak)
class FakturPajakAdmin(admin.ModelAdmin):
    list_display = ["faktur_number", "nature", "partner", "date", "dpp", "ppn", "status", "company"]


@admin.register(WithholdingTax)
class WithholdingTaxAdmin(admin.ModelAdmin):
    list_display = ["bukti_potong_number", "pph_type", "partner", "date", "base_amount", "amount", "company"]


@admin.register(TaxPeriod)
class TaxPeriodAdmin(admin.ModelAdmin):
    list_display = ["name", "month", "year", "is_reported", "company"]


@admin.register(EfakturExport)
class EfakturExportAdmin(admin.ModelAdmin):
    list_display = ["period", "note", "company"]
