from django.contrib import admin

from .models import PurchaseOrder, VendorBill, VendorBillLine, VendorPayment


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ["number", "partner", "date", "status", "total", "company"]


@admin.register(VendorBill)
class VendorBillAdmin(admin.ModelAdmin):
    list_display = ["number", "partner", "date", "status", "total", "company"]


@admin.register(VendorBillLine)
class VendorBillLineAdmin(admin.ModelAdmin):
    list_display = ["bill", "description", "quantity", "unit_price", "line_total"]


@admin.register(VendorPayment)
class VendorPaymentAdmin(admin.ModelAdmin):
    list_display = ["partner", "date", "amount", "method", "company"]
