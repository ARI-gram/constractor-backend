# billing/admin.py
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import (
    SubscriptionPlan,
    Subscription,
    BillingInvoice,
    BillingPayment,
    UsageLog,
    PaymentMethod
)


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = [
        'display_name', 'name', 'monthly_price', 'yearly_price',
        'max_users', 'max_sites', 'is_active', 'subscription_count'
    ]
    list_filter = ['is_active', 'name']
    search_fields = ['display_name', 'name', 'description']
    ordering = ['sort_order', 'monthly_price']

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'display_name', 'description', 'sort_order', 'is_active')
        }),
        ('Pricing', {
            'fields': ('monthly_price', 'yearly_price')
        }),
        ('Limits', {
            'fields': ('max_users', 'max_sites', 'max_storage_gb', 'max_items')
        }),
        ('Features', {
            'fields': (
                'has_api_access', 'has_advanced_reports',
                'has_priority_support', 'has_audit_logs',
                'has_custom_branding'
            )
        }),
    )

    def subscription_count(self, obj):
        count = obj.subscriptions.count()
        return format_html(
            '<span style="color: {};">{}</span>',
            'green' if count > 0 else 'gray',
            count
        )
    subscription_count.short_description = 'Active Subscriptions'


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = [
        'company', 'plan', 'status', 'billing_cycle',
        'current_period_end', 'auto_renew', 'created_at'
    ]
    list_filter = ['status', 'billing_cycle', 'auto_renew', 'plan']
    search_fields = ['company__name', 'billing_email']
    readonly_fields = [
        'trial_starts_at', 'trial_ends_at',
        'current_period_start', 'current_period_end',
        'cancelled_at', 'created_at', 'updated_at'
    ]
    raw_id_fields = ['company', 'plan']

    fieldsets = (
        ('Subscription Details', {
            'fields': ('company', 'plan', 'status', 'billing_cycle')
        }),
        ('Billing', {
            'fields': ('billing_email', 'auto_renew', 'payment_failure_count')
        }),
        ('Trial Period', {
            'fields': ('trial_starts_at', 'trial_ends_at'),
            'classes': ('collapse',)
        }),
        ('Current Period', {
            'fields': ('current_period_start', 'current_period_end')
        }),
        ('Cancellation', {
            'fields': ('cancelled_at', 'cancellation_reason'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('company', 'plan')


@admin.register(BillingInvoice)
class BillingInvoiceAdmin(admin.ModelAdmin):
    list_display = [
        'invoice_number', 'company_name', 'total_amount',
        'amount_paid', 'balance_due_display', 'status',
        'invoice_date', 'due_date', 'is_overdue'
    ]
    list_filter = ['status', 'invoice_date', 'due_date']
    search_fields = ['invoice_number', 'subscription__company__name']
    readonly_fields = [
        'invoice_number', 'tax_amount', 'total_amount',
        'amount_paid', 'balance_due', 'paid_at',
        'payment_attempts', 'last_payment_attempt',
        'created_at', 'updated_at'
    ]
    raw_id_fields = ['subscription']
    date_hierarchy = 'invoice_date'

    fieldsets = (
        ('Invoice Details', {
            'fields': ('subscription', 'invoice_number', 'status')
        }),
        ('Amounts', {
            'fields': (
                'subtotal', 'tax_rate', 'tax_amount',
                'discount_amount', 'total_amount', 'amount_paid', 'balance_due'
            )
        }),
        ('Dates', {
            'fields': ('invoice_date', 'due_date', 'paid_at')
        }),
        ('Period', {
            'fields': ('period_start', 'period_end')
        }),
        ('Payment Tracking', {
            'fields': ('payment_attempts', 'last_payment_attempt'),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )

    def company_name(self, obj):
        return obj.subscription.company.name
    company_name.short_description = 'Company'
    company_name.admin_order_field = 'subscription__company__name'

    def balance_due_display(self, obj):
        balance = obj.balance_due
        color = 'red' if balance > 0 else 'green'
        return format_html(
            '<span style="color: {};">KES {:,.2f}</span>',
            color, balance
        )
    balance_due_display.short_description = 'Balance Due'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'subscription__company'
        )


@admin.register(BillingPayment)
class BillingPaymentAdmin(admin.ModelAdmin):
    list_display = [
        'payment_number', 'company_name', 'amount',
        'payment_method', 'payment_status', 'payment_date'
    ]
    list_filter = ['payment_method', 'payment_status', 'payment_date']
    search_fields = [
        'payment_number', 'transaction_id',
        'mpesa_receipt_number', 'invoice__invoice_number'
    ]
    readonly_fields = ['payment_number', 'created_at', 'updated_at']
    raw_id_fields = ['invoice', 'processed_by']
    date_hierarchy = 'payment_date'

    fieldsets = (
        ('Payment Details', {
            'fields': (
                'invoice', 'payment_number', 'amount',
                'payment_method', 'payment_status', 'payment_date'
            )
        }),
        ('Transaction Details', {
            'fields': (
                'transaction_id', 'gateway_response',
                'mpesa_receipt_number', 'phone_number'
            )
        }),
        ('Processing', {
            'fields': ('processed_by',)
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )

    def company_name(self, obj):
        return obj.invoice.subscription.company.name
    company_name.short_description = 'Company'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'invoice__subscription__company'
        )


@admin.register(UsageLog)
class UsageLogAdmin(admin.ModelAdmin):
    list_display = [
        'company', 'metric_type', 'quantity',
        'period_start', 'period_end', 'recorded_at'
    ]
    list_filter = ['metric_type', 'recorded_at', 'period_start']
    search_fields = ['company__name']
    readonly_fields = ['recorded_at']
    raw_id_fields = ['company']
    date_hierarchy = 'recorded_at'


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = [
        'company', 'payment_type', 'display_method',
        'is_default', 'is_active', 'created_at'
    ]
    list_filter = ['payment_type', 'is_default', 'is_active']
    search_fields = ['company__name']
    raw_id_fields = ['company']

    fieldsets = (
        ('Basic Information', {
            'fields': ('company', 'payment_type', 'is_default', 'is_active')
        }),
        ('Card Details', {
            'fields': (
                'card_last4', 'card_brand',
                'card_exp_month', 'card_exp_year'
            ),
            'classes': ('collapse',)
        }),
        ('M-Pesa Details', {
            'fields': ('mpesa_phone',),
            'classes': ('collapse',)
        }),
        ('Bank Details', {
            'fields': ('bank_name', 'account_last4'),
            'classes': ('collapse',)
        }),
        ('Gateway', {
            'fields': ('gateway_token',),
            'classes': ('collapse',)
        }),
    )

    def display_method(self, obj):
        return str(obj)
    display_method.short_description = 'Payment Method'
