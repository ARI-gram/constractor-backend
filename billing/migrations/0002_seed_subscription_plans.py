# billing/migrations/XXXX_seed_subscription_plans.py
from django.db import migrations
from decimal import Decimal


def seed_subscription_plans(apps, schema_editor):
    """Seed default subscription plans - runs once on migration"""
    SubscriptionPlan = apps.get_model('billing', 'SubscriptionPlan')

    plans = [
        {
            'name': 'trial',
            'display_name': 'Trial',
            'description': '14-day free trial with basic features',
            'monthly_price': Decimal('0.00'),
            'yearly_price': Decimal('0.00'),
            'max_users': 5,
            'max_sites': 2,
            'max_storage_gb': 1,
            'max_items': 50,
            'is_active': True,
            'sort_order': 0,
        },
        {
            'name': 'starter',
            'display_name': 'Starter',
            'description': 'Perfect for small teams',
            'monthly_price': Decimal('2000.00'),
            'yearly_price': Decimal('20000.00'),
            'max_users': 10,
            'max_sites': 5,
            'max_storage_gb': 5,
            'max_items': 200,
            'has_advanced_reports': True,
            'is_active': True,
            'sort_order': 1,
        },
        {
            'name': 'growth',
            'display_name': 'Growth',
            'description': 'For growing businesses',
            'monthly_price': Decimal('5000.00'),
            'yearly_price': Decimal('50000.00'),
            'max_users': 25,
            'max_sites': 15,
            'max_storage_gb': 20,
            'max_items': 1000,
            'has_api_access': True,
            'has_advanced_reports': True,
            'has_priority_support': True,
            'is_active': True,
            'sort_order': 2,
        },
        {
            'name': 'enterprise',
            'display_name': 'Enterprise',
            'description': 'For large organizations',
            'monthly_price': Decimal('15000.00'),
            'yearly_price': Decimal('150000.00'),
            'max_users': 100,
            'max_sites': 50,
            'max_storage_gb': 100,
            'max_items': 10000,
            'has_api_access': True,
            'has_advanced_reports': True,
            'has_priority_support': True,
            'has_audit_logs': True,
            'has_custom_branding': True,
            'is_active': True,
            'sort_order': 3,
        },
    ]

    for plan_data in plans:
        SubscriptionPlan.objects.get_or_create(
            name=plan_data['name'],
            defaults=plan_data
        )


def remove_plans(apps, schema_editor):
    """Rollback function"""
    SubscriptionPlan = apps.get_model('billing', 'SubscriptionPlan')
    SubscriptionPlan.objects.filter(
        name__in=['trial', 'starter', 'growth', 'enterprise']
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('billing', '0001_initial'),  # Update this to your last migration
    ]

    operations = [
        migrations.RunPython(seed_subscription_plans, remove_plans),
    ]
