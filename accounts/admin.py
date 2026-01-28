# accounts/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Company, User


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = [
        'name',
        'subscription_plan',
        'subscription_status',
        'user_count',
        'max_users',
        'max_sites',
        'trial_ends_at',
        'created_at'
    ]
    list_filter = ['subscription_plan', 'subscription_status', 'created_at']
    search_fields = ['name']
    readonly_fields = ['created_at', 'updated_at', 'user_count']

    fieldsets = (
        ('Company Information', {
            'fields': ('name',)
        }),
        ('Subscription', {
            'fields': (
                'subscription_plan',
                'subscription_status',
                'trial_ends_at',
                'subscription_started_at',
                'subscription_ends_at'
            )
        }),
        ('Limits', {
            'fields': ('max_sites', 'max_users', 'user_count')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = [
        'username',
        'email',
        'first_name',
        'last_name',
        'company',
        'role',
        'is_active',
        'created_at'
    ]
    list_filter = ['role', 'is_active', 'company', 'created_at']
    search_fields = ['username', 'email', 'first_name', 'last_name']

    fieldsets = (
        (None, {
            'fields': ('username', 'password')
        }),
        ('Personal Info', {
            'fields': ('first_name', 'last_name', 'email', 'phone')
        }),
        ('Company & Role', {
            'fields': ('company', 'role')
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'classes': ('collapse',)
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'company', 'role'),
        }),
    )

    readonly_fields = ['created_at', 'updated_at', 'date_joined', 'last_login']
