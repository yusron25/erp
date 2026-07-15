from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    Company,
    FiscalYear,
    Partner,
    Period,
    Product,
    TaxCode,
    UnitOfMeasure,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (("ERP", {"fields": ("role", "phone")}),)
    list_display = ("username", "email", "role", "is_active", "is_staff")
    list_filter = BaseUserAdmin.list_filter + ("role",)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "npwp", "currency", "is_active")
    search_fields = ("name", "npwp")


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "npwp", "is_active", "company")
    list_filter = ("kind", "is_active")
    search_fields = ("name", "code", "npwp")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "kind", "sale_price", "is_active", "company")
    list_filter = ("kind", "is_active")
    search_fields = ("name", "code")


@admin.register(TaxCode)
class TaxCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "tax_type", "nature", "rate", "is_active")
    list_filter = ("tax_type", "nature")


admin.site.register(FiscalYear)
admin.site.register(Period)
admin.site.register(UnitOfMeasure)

admin.site.site_header = "ERP Administration"
admin.site.site_title = "ERP Admin"
admin.site.index_title = "Manajemen Sistem"
