from django.contrib import admin
from .models import Item, Stock, DamageReport


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ['item_code', 'name', 'item_type', 'unit',
                    'unit_price', 'total_stock', 'is_active']
    list_filter = ['item_type', 'is_active', 'requires_condition_check']
    search_fields = ['name', 'item_code', 'description']
    readonly_fields = ['created_at', 'updated_at', 'total_stock']

    fieldsets = (
        ('Basic Information', {
            'fields': ('company', 'name', 'item_code', 'description', 'is_active')
        }),
        ('Classification', {
            'fields': ('item_type', 'unit', 'requires_condition_check')
        }),
        ('Pricing & Consumption', {
            'fields': ('unit_price', 'expected_consumption_rate')
        }),
        ('Stock Summary', {
            'fields': ('total_stock',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ['item', 'location', 'quantity', 'condition',
                    'assigned_to', 'updated_at']
    list_filter = ['condition', 'location__location_type', 'updated_at']
    search_fields = ['item__name', 'item__item_code', 'location__name']
    readonly_fields = ['updated_at']
    autocomplete_fields = ['item', 'location', 'assigned_to']

    fieldsets = (
        ('Stock Information', {
            'fields': ('item', 'location', 'quantity', 'condition')
        }),
        ('Assignment', {
            'fields': ('assigned_to',),
            'classes': ('collapse',)
        }),
        ('Timestamp', {
            'fields': ('updated_at',),
            'classes': ('collapse',)
        }),
    )


@admin.register(DamageReport)
class DamageReportAdmin(admin.ModelAdmin):
    list_display = ['id', 'stock', 'reported_by', 'is_repairable',
                    'estimated_repair_cost', 'created_at']
    list_filter = ['is_repairable', 'created_at']
    search_fields = ['stock__item__name', 'description']
    readonly_fields = ['created_at']
    autocomplete_fields = ['stock', 'reported_by', 'last_assigned_to']

    fieldsets = (
        ('Damage Information', {
            'fields': ('stock', 'reported_by', 'description', 'photo')
        }),
        ('Assessment', {
            'fields': ('is_repairable', 'estimated_repair_cost', 'last_assigned_to')
        }),
        ('Timestamp', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
