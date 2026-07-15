from django.contrib import admin

from .models import SalesOrder, SalesOrderLine


class SalesOrderLineInline(admin.TabularInline):
    model = SalesOrderLine
    extra = 0


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ("number", "date", "partner", "status", "total")
    list_filter = ("status",)
    search_fields = ("number", "partner__name")
    inlines = [SalesOrderLineInline]
