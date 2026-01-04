from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import timedelta


class Company(models.Model):
    """Multi-tenant company model"""
    SUBSCRIPTION_CHOICES = [
        ('trial', 'Trial'),
        ('free', 'Free'),
        ('starter', 'Starter'),
        ('growth', 'Growth'),
        ('enterprise', 'Enterprise'),
    ]

    STATUS_CHOICES = [
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]

    name = models.CharField(max_length=255)
    subscription_plan = models.CharField(
        max_length=20, choices=SUBSCRIPTION_CHOICES, default='trial')
    subscription_status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='active')
    trial_ends_at = models.DateTimeField(null=True, blank=True)
    subscription_started_at = models.DateTimeField(null=True, blank=True)
    subscription_ends_at = models.DateTimeField(null=True, blank=True)

    # Limits based on plan
    max_sites = models.IntegerField(default=1)
    max_users = models.IntegerField(default=5)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Companies'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Set trial period on creation
        if not self.pk and not self.trial_ends_at:
            self.trial_ends_at = timezone.now() + timedelta(days=14)
        super().save(*args, **kwargs)

    @property
    def is_trial_active(self):
        if self.trial_ends_at:
            return timezone.now() < self.trial_ends_at
        return False

    @property
    def days_until_expiry(self):
        if self.trial_ends_at:
            delta = self.trial_ends_at - timezone.now()
            return max(0, delta.days)
        return 0


class User(AbstractUser):
    """Custom user model with role-based access"""
    ROLE_CHOICES = [
        ('admin', 'System Admin'),
        ('operations_manager', 'Operations Manager'),
        ('warehouse_manager', 'Warehouse Manager'),
        ('warehouse_keeper', 'Warehouse Keeper'),
        ('site_manager', 'Site Manager'),
        ('site_foreman', 'Site Foreman'),
        ('site_keeper', 'Site Storekeeper'),
        ('driver', 'Driver/Transport Officer'),
        ('auditor', 'Auditor'),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='users', null=True, blank=True)
    role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=20, blank=True)

    # Additional fields
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_full_name()} ({self.company.name})"

    @property
    def can_approve_requests(self):
        return self.role in ['warehouse_manager', 'operations_manager', 'admin']

    @property
    def can_dispatch(self):
        return self.role in ['warehouse_keeper', 'warehouse_manager', 'admin']

    @property
    def can_request_items(self):
        return self.role in ['site_foreman', 'site_manager', 'site_keeper']
