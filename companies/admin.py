'''
# companies/admin.py
from django.contrib import admin
from accounts.models import Company 


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = [
        'name',
        'user_count',
        'max_users',
        'max_sites',
        'created_at'
    ]
    list_filter = ['created_at']
    search_fields = ['name']
    readonly_fields = ['created_at', 'updated_at', 'user_count']

    fieldsets = (
        ('Company Information', {
            'fields': ('name',)
        }),
        ('Limits', {
            'fields': ('max_sites', 'max_users', 'user_count')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
'''
