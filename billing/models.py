# billing/models.py
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator
from datetime import timedelta
from accounts.models import Company, User


class SubscriptionPlan(models.Model):
    """Available subscription plans"""
    PLAN_TYPES = [
        ('trial', 'Trial'),
        ('free', 'Free'),
        ('starter', 'Starter'),
        ('growth', 'Growth'),
        ('enterprise', 'Enterprise'),
    ]

    name = models.CharField(max_length=50, choices=PLAN_TYPES, unique=True)
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    # Pricing
    monthly_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    yearly_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        null=True, blank=True,
        validators=[MinValueValidator(0)]
    )

    # Limits
    max_users = models.IntegerField(
        default=5, validators=[MinValueValidator(1)])
    max_sites = models.IntegerField(
        default=1, validators=[MinValueValidator(1)])
    max_storage_gb = models.IntegerField(
        default=5, validators=[MinValueValidator(1)])
    max_items = models.IntegerField(
        default=100, validators=[MinValueValidator(1)])

    # Features
    has_api_access = models.BooleanField(default=False)
    has_advanced_reports = models.BooleanField(default=False)
    has_priority_support = models.BooleanField(default=False)
    has_audit_logs = models.BooleanField(default=False)
    has_custom_branding = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'monthly_price']
        verbose_name = 'Subscription Plan'
        verbose_name_plural = 'Subscription Plans'

    def __str__(self):
        return f"{self.display_name} - KES {self.monthly_price}/mo"

    @property
    def yearly_discount_percentage(self):
        """Calculate discount percentage for yearly billing"""
        if self.yearly_price and self.monthly_price > 0:
            monthly_total = self.monthly_price * 12
            discount = ((monthly_total - self.yearly_price) /
                        monthly_total) * 100
            return round(discount, 1)
        return 0


class Subscription(models.Model):
    """Company subscriptions"""
    STATUS_CHOICES = [
        ('trial', 'Trial'),
        ('active', 'Active'),
        ('past_due', 'Past Due'),
        ('suspended', 'Suspended'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]

    BILLING_CYCLE = [
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    ]

    company = models.OneToOneField(
        Company, on_delete=models.CASCADE, related_name='subscription'
    )
    plan = models.ForeignKey(
        SubscriptionPlan, on_delete=models.PROTECT, related_name='subscriptions'
    )

    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='trial')
    billing_cycle = models.CharField(
        max_length=20, choices=BILLING_CYCLE, default='monthly')

    # Dates
    trial_starts_at = models.DateTimeField(null=True, blank=True)
    trial_ends_at = models.DateTimeField(null=True, blank=True)
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField()
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)

    # Billing
    billing_email = models.EmailField()
    auto_renew = models.BooleanField(default=True)

    # Payment reminders
    last_payment_reminder_sent = models.DateTimeField(null=True, blank=True)
    payment_failure_count = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Subscription'
        verbose_name_plural = 'Subscriptions'

    def __str__(self):
        return f"{self.company.name} - {self.plan.display_name} ({self.status})"

    def save(self, *args, **kwargs):
        is_new = not self.pk

        if is_new:
            # Set initial period
            now = timezone.now()

            if self.status == 'trial':
                self.trial_starts_at = now
                self.trial_ends_at = now + timedelta(days=14)
                self.current_period_start = now
                self.current_period_end = self.trial_ends_at
            else:
                self.current_period_start = now
                if self.billing_cycle == 'yearly':
                    self.current_period_end = now + timedelta(days=365)
                else:
                    self.current_period_end = now + timedelta(days=30)

        super().save(*args, **kwargs)

        # Update company limits
        if self.company:
            self.company.max_users = self.plan.max_users
            self.company.max_sites = self.plan.max_sites
            self.company.save(update_fields=['max_users', 'max_sites'])

    @property
    def is_trial_active(self):
        if self.trial_ends_at and self.status == 'trial':
            return timezone.now() < self.trial_ends_at
        return False

    @property
    def days_until_renewal(self):
        if self.current_period_end:
            delta = self.current_period_end - timezone.now()
            return max(0, delta.days)
        return 0

    @property
    def days_until_trial_end(self):
        if self.trial_ends_at and self.status == 'trial':
            delta = self.trial_ends_at - timezone.now()
            return max(0, delta.days)
        return 0

    @property
    def current_price(self):
        """Get current subscription price based on billing cycle"""
        if self.billing_cycle == 'yearly':
            return self.plan.yearly_price or (self.plan.monthly_price * 12)
        return self.plan.monthly_price

    def renew(self):
        """Renew subscription for next period"""
        if self.billing_cycle == 'yearly':
            self.current_period_end = self.current_period_end + \
                timedelta(days=365)
        else:
            self.current_period_end = self.current_period_end + \
                timedelta(days=30)

        self.current_period_start = timezone.now()
        self.status = 'active'
        self.payment_failure_count = 0
        self.save()

    def cancel(self, reason=''):
        """Cancel subscription"""
        self.status = 'cancelled'
        self.cancelled_at = timezone.now()
        self.cancellation_reason = reason
        self.auto_renew = False
        self.save()


class BillingInvoice(models.Model):
    """Billing invoices for subscriptions"""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('open', 'Open'),
        ('paid', 'Paid'),
        ('void', 'Void'),
        ('uncollectible', 'Uncollectible'),
    ]

    subscription = models.ForeignKey(
        Subscription, on_delete=models.CASCADE, related_name='invoices'
    )
    invoice_number = models.CharField(
        max_length=50, unique=True, editable=False)

    # Amounts
    subtotal = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    tax_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="Tax rate as percentage (e.g., 16 for 16%)"
    )
    tax_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    discount_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    amount_paid = models.DecimalField(
        max_digits=10, decimal_places=2, default=0)

    # Dates
    invoice_date = models.DateField()
    due_date = models.DateField()
    paid_at = models.DateTimeField(null=True, blank=True)

    # Period covered
    period_start = models.DateField()
    period_end = models.DateField()

    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='draft')
    notes = models.TextField(blank=True)

    # Payment tracking
    payment_attempts = models.IntegerField(default=0)
    last_payment_attempt = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-invoice_date']
        verbose_name = 'Invoice'
        verbose_name_plural = 'Invoices'
        indexes = [
            models.Index(fields=['subscription', 'status']),
            models.Index(fields=['invoice_date']),
            models.Index(fields=['due_date']),
        ]

    def __str__(self):
        return f"{self.invoice_number} - {self.subscription.company.name} - KES {self.total_amount}"

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            # Generate invoice number: INV-YYYY-NNNNN
            from django.db.models import Max
            year = timezone.now().year
            last_invoice = BillingInvoice.objects.filter(
                invoice_number__startswith=f'INV-{year}'
            ).aggregate(Max('id'))

            next_num = (last_invoice['id__max'] or 0) + 1
            self.invoice_number = f"INV-{year}-{next_num:05d}"

        # Calculate totals
        self.tax_amount = (self.subtotal * self.tax_rate) / 100
        self.total_amount = self.subtotal + self.tax_amount - self.discount_amount

        super().save(*args, **kwargs)

    @property
    def balance_due(self):
        return self.total_amount - self.amount_paid

    @property
    def is_overdue(self):
        return (
            self.status == 'open' and
            self.due_date < timezone.now().date()
        )

    @property
    def days_overdue(self):
        if self.is_overdue:
            delta = timezone.now().date() - self.due_date
            return delta.days
        return 0


class BillingPayment(models.Model):
    """Payments for invoices"""
    PAYMENT_METHODS = [
        ('mpesa', 'M-Pesa'),
        ('card', 'Credit/Debit Card'),
        ('bank_transfer', 'Bank Transfer'),
        ('paypal', 'PayPal'),
        ('stripe', 'Stripe'),
        ('manual', 'Manual Payment'),
    ]

    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]

    invoice = models.ForeignKey(
        BillingInvoice, on_delete=models.CASCADE, related_name='payments'
    )
    payment_number = models.CharField(
        max_length=50, unique=True, editable=False)

    amount = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS, default='pending')

    # Payment gateway details
    transaction_id = models.CharField(max_length=200, blank=True)
    gateway_response = models.JSONField(null=True, blank=True)

    # M-Pesa specific
    mpesa_receipt_number = models.CharField(max_length=100, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)

    payment_date = models.DateTimeField()
    processed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='processed_payments'
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-payment_date']
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'

    def __str__(self):
        return f"{self.payment_number} - KES {self.amount} ({self.payment_status})"

    def save(self, *args, **kwargs):
        if not self.payment_number:
            from django.db.models import Max
            year = timezone.now().year
            last_payment = BillingPayment.objects.filter(
                payment_number__startswith=f'PAY-{year}'
            ).aggregate(Max('id'))

            next_num = (last_payment['id__max'] or 0) + 1
            self.payment_number = f"PAY-{year}-{next_num:05d}"

        super().save(*args, **kwargs)

        # Update invoice when payment is completed
        if self.payment_status == 'completed':
            self.invoice.amount_paid += self.amount

            if self.invoice.amount_paid >= self.invoice.total_amount:
                self.invoice.status = 'paid'
                self.invoice.paid_at = timezone.now()

            self.invoice.save()

            # Update subscription if invoice is fully paid
            if self.invoice.status == 'paid':
                subscription = self.invoice.subscription
                if subscription.status in ['past_due', 'suspended']:
                    subscription.status = 'active'
                    subscription.payment_failure_count = 0
                    subscription.save()


class UsageLog(models.Model):
    """Track usage for billing purposes"""
    METRIC_TYPES = [
        ('api_calls', 'API Calls'),
        ('storage_gb', 'Storage (GB)'),
        ('users', 'Active Users'),
        ('items', 'Inventory Items'),
        ('movements', 'Stock Movements'),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='usage_logs'
    )

    metric_type = models.CharField(max_length=50, choices=METRIC_TYPES)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)

    recorded_at = models.DateTimeField(auto_now_add=True)
    period_start = models.DateField()
    period_end = models.DateField()

    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-recorded_at']
        verbose_name = 'Usage Log'
        verbose_name_plural = 'Usage Logs'
        indexes = [
            models.Index(fields=['company', 'metric_type', '-recorded_at']),
            models.Index(fields=['period_start', 'period_end']),
        ]

    def __str__(self):
        return f"{self.company.name} - {self.metric_type}: {self.quantity}"


class PaymentMethod(models.Model):
    """Saved payment methods for companies"""
    PAYMENT_TYPES = [
        ('card', 'Credit/Debit Card'),
        ('mpesa', 'M-Pesa'),
        ('bank', 'Bank Account'),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='payment_methods'
    )

    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPES)
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    # Card details (tokenized)
    card_last4 = models.CharField(max_length=4, blank=True)
    card_brand = models.CharField(max_length=20, blank=True)
    card_exp_month = models.IntegerField(null=True, blank=True)
    card_exp_year = models.IntegerField(null=True, blank=True)

    # M-Pesa details
    mpesa_phone = models.CharField(max_length=20, blank=True)

    # Bank details
    bank_name = models.CharField(max_length=100, blank=True)
    account_last4 = models.CharField(max_length=4, blank=True)

    # Gateway token (for stored payment methods)
    gateway_token = models.CharField(max_length=200, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_default', '-created_at']
        verbose_name = 'Payment Method'
        verbose_name_plural = 'Payment Methods'

    def __str__(self):
        if self.payment_type == 'card':
            return f"{self.card_brand} ****{self.card_last4}"
        elif self.payment_type == 'mpesa':
            return f"M-Pesa {self.mpesa_phone}"
        elif self.payment_type == 'bank':
            return f"{self.bank_name} ****{self.account_last4}"
        return f"{self.payment_type}"

    def save(self, *args, **kwargs):
        # Ensure only one default payment method per company
        if self.is_default:
            PaymentMethod.objects.filter(
                company=self.company, is_default=True
            ).update(is_default=False)

        super().save(*args, **kwargs)
