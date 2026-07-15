from django.contrib import admin

from .models import CreditNote, CustomerPayment, SalesInvoice, SalesInvoiceLine


@admin.register(SalesInvoice)
class SalesInvoiceAdmin(admin.ModelAdmin):
    list_display = ["number", "partner", "date", "status", "total", "company"]


@admin.register(SalesInvoiceLine)
class SalesInvoiceLineAdmin(admin.ModelAdmin):
    list_display = ["invoice", "description", "quantity", "unit_price", "line_total"]


@admin.register(CustomerPayment)
class CustomerPaymentAdmin(admin.ModelAdmin):
    list_display = ["partner", "date", "amount", "method", "company"]


@admin.register(CreditNote)
class CreditNoteAdmin(admin.ModelAdmin):
    list_display = ["partner", "date", "amount", "company"]
