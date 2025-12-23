# core/admin.py
from django.contrib import admin
from core.models import Customer, Branch

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['customer_id', 'first_name', 'last_name', 'status', 'email']
    search_fields = ['customer_id', 'first_name', 'last_name', 'email']
    autocomplete_fields = ['assigned_sales_rep']  # This requires CustomUser to be registered in admin
@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ['name', 'location']
    search_fields = ['name']
