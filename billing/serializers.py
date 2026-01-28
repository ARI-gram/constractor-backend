# billing/serializers.py
from rest_framework import serializers
from .models import (
    SubscriptionPlan,
    Subscription,
    BillingInvoice,
    BillingPayment,
    UsageLog,
    PaymentMethod
)


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    yearly_discount_percentage = serializers.ReadOnlyField()

    class Meta:
        model = SubscriptionPlan
        fields = [
            'id', 'name', 'display_name', 'description',
            'monthly_price', 'yearly_price', 'yearly_discount_percentage',
            'max_users', 'max_sites', 'max_storage_gb', 'max_items',
            'has_api_access', 'has_advanced_reports', 'has_priority_support',
            'has_audit_logs', 'has_custom_branding',
            'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class SubscriptionSerializer(serializers.ModelSerializer):
    plan_details = SubscriptionPlanSerializer(source='plan', read_only=True)
    company_name = serializers.CharField(source='company.name', read_only=True)
    is_trial_active = serializers.ReadOnlyField()
    days_until_renewal = serializers.ReadOnlyField()
    days_until_trial_end = serializers.ReadOnlyField()
    current_price = serializers.ReadOnlyField()

    class Meta:
        model = Subscription
        fields = [
            'id', 'company', 'company_name', 'plan', 'plan_details',
            'status', 'billing_cycle', 'billing_email', 'auto_renew',
            'trial_starts_at', 'trial_ends_at', 'is_trial_active',
            'current_period_start', 'current_period_end',
            'days_until_renewal', 'days_until_trial_end',
            'cancelled_at', 'cancellation_reason',
            'current_price', 'payment_failure_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'trial_starts_at', 'trial_ends_at',
            'current_period_start', 'current_period_end',
            'cancelled_at', 'payment_failure_count',
            'created_at', 'updated_at'
        ]


class BillingInvoiceSerializer(serializers.ModelSerializer):
    subscription_details = SubscriptionSerializer(
        source='subscription', read_only=True)
    company_name = serializers.CharField(
        source='subscription.company.name', read_only=True
    )
    balance_due = serializers.ReadOnlyField()
    is_overdue = serializers.ReadOnlyField()
    days_overdue = serializers.ReadOnlyField()

    class Meta:
        model = BillingInvoice
        fields = [
            'id', 'subscription', 'subscription_details', 'company_name',
            'invoice_number', 'status',
            'subtotal', 'tax_rate', 'tax_amount', 'discount_amount',
            'total_amount', 'amount_paid', 'balance_due',
            'invoice_date', 'due_date', 'paid_at',
            'period_start', 'period_end',
            'is_overdue', 'days_overdue',
            'payment_attempts', 'last_payment_attempt',
            'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'invoice_number', 'tax_amount', 'total_amount',
            'amount_paid', 'paid_at', 'payment_attempts',
            'last_payment_attempt', 'created_at', 'updated_at'
        ]


class BillingPaymentSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(
        source='invoice.invoice_number', read_only=True
    )
    company_name = serializers.CharField(
        source='invoice.subscription.company.name', read_only=True
    )
    processed_by_name = serializers.CharField(
        source='processed_by.get_full_name', read_only=True
    )

    class Meta:
        model = BillingPayment
        fields = [
            'id', 'invoice', 'invoice_number', 'company_name',
            'payment_number', 'amount', 'payment_method', 'payment_status',
            'transaction_id', 'gateway_response',
            'mpesa_receipt_number', 'phone_number',
            'payment_date', 'processed_by', 'processed_by_name',
            'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'payment_number', 'created_at', 'updated_at'
        ]


class UsageLogSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)

    class Meta:
        model = UsageLog
        fields = [
            'id', 'company', 'company_name', 'metric_type',
            'quantity', 'period_start', 'period_end',
            'notes', 'recorded_at'
        ]
        read_only_fields = ['id', 'recorded_at']


class PaymentMethodSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = PaymentMethod
        fields = [
            'id', 'company', 'company_name', 'payment_type',
            'is_default', 'is_active', 'display_name',
            'card_last4', 'card_brand', 'card_exp_month', 'card_exp_year',
            'mpesa_phone', 'bank_name', 'account_last4',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
        extra_kwargs = {
            'gateway_token': {'write_only': True}
        }

    def get_display_name(self, obj):
        return str(obj)


# DTOs for specific actions

class CreateSubscriptionDTO(serializers.Serializer):
    """Create a new subscription for a company"""
    company_id = serializers.IntegerField()
    plan_id = serializers.IntegerField()
    billing_cycle = serializers.ChoiceField(
        choices=['monthly', 'yearly'],
        default='monthly'
    )
    billing_email = serializers.EmailField()
    start_with_trial = serializers.BooleanField(default=True)


class UpgradeSubscriptionDTO(serializers.Serializer):
    """Upgrade/downgrade subscription plan"""
    new_plan_id = serializers.IntegerField()
    billing_cycle = serializers.ChoiceField(
        choices=['monthly', 'yearly'],
        required=False
    )
    apply_immediately = serializers.BooleanField(default=True)


class CancelSubscriptionDTO(serializers.Serializer):
    """Cancel subscription"""
    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )
    cancel_immediately = serializers.BooleanField(default=False)


class ProcessPaymentDTO(serializers.Serializer):
    """Process a payment for an invoice"""
    invoice_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    payment_method = serializers.ChoiceField(
        choices=['mpesa', 'card', 'bank_transfer',
                 'paypal', 'stripe', 'manual']
    )
    transaction_id = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=200
    )
    mpesa_receipt_number = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100
    )
    phone_number = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=20
    )
    notes = serializers.CharField(
        required=False,
        allow_blank=True
    )
