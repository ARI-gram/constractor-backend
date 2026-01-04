from django.db import models
from accounts.models import Company


class Location(models.Model):
    """Warehouses and construction sites"""
    TYPE_CHOICES = [
        ('warehouse', 'Warehouse'),
        ('site', 'Construction Site'),
    ]

    STATUS_CHOICES = [
        ('operational', 'Operational'),
        ('low_stock', 'Low Stock'),
        ('critical', 'Critical'),
        ('inactive', 'Inactive'),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='locations')
    name = models.CharField(max_length=255)
    location_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    address = models.TextField(blank=True)
    contact_person = models.CharField(max_length=255, blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='operational')

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        unique_together = ['company', 'name']

    def __str__(self):
        return f"{self.name} ({self.get_location_type_display()})"

    @property
    def total_items(self):
        """Count unique items at this location"""
        return self.stocks.count()

    @property
    def total_stock_value(self):
        """Calculate total value of stock at location"""
        from django.db.models import Sum, F
        total = self.stocks.aggregate(
            total=Sum(F('quantity') * F('item__unit_price'))
        )['total']
        return total or 0
