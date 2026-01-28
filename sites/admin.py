from django.contrib import admin
from .models import Location


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ['name', 'location_type', 'status', 'total_items',
                    'total_stock_value', 'is_active']
    list_filter = ['location_type', 'status', 'is_active', 'created_at']
    search_fields = ['name', 'address', 'contact_person', 'contact_phone']
    readonly_fields = ['total_items',
                       'total_stock_value', 'created_at', 'updated_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('company', 'name', 'location_type', 'status', 'is_active')
        }),
        ('Contact Details', {
            'fields': ('address', 'contact_person', 'contact_phone')
        }),
        ('Stock Summary', {
            'fields': ('total_items', 'total_stock_value'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
