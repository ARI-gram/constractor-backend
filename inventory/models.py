from django.db import models
from accounts.models import Company
from sites.models import Location


class Item(models.Model):
    """Master item catalog"""
    TYPE_CHOICES = [
        ('consumable', 'Consumable (Not Returned)'),
        ('returnable', 'Returnable/Reusable'),
    ]

    UNIT_CHOICES = [
        ('pcs', 'Pieces'),
        ('bags', 'Bags'),
        ('kg', 'Kilograms'),
        ('m', 'Meters'),
        ('m2', 'Square Meters'),
        ('m3', 'Cubic Meters'),
        ('liters', 'Liters'),
        ('set', 'Set'),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=255)
    item_code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    item_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES)
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, default=0)

    # For consumables: track expected consumption
    expected_consumption_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Expected usage per day/project"
    )

    # For returnables: track condition
    requires_condition_check = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        unique_together = ['company', 'item_code']

    def __str__(self):
        return f"{self.item_code} - {self.name}"

    @property
    def total_stock(self):
        """Total quantity across all locations"""
        return self.stocks.aggregate(total=models.Sum('quantity'))['total'] or 0


class Stock(models.Model):
    """Current stock levels at each location"""
    CONDITION_CHOICES = [
        ('good', 'Good'),
        ('damaged', 'Damaged'),
        ('under_repair', 'Under Repair'),
        ('lost', 'Lost'),
    ]

    item = models.ForeignKey(
        Item, on_delete=models.CASCADE, related_name='stocks')
    location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name='stocks')
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    condition = models.CharField(
        max_length=20, choices=CONDITION_CHOICES, default='good')

    # For returnables assigned to specific users
    assigned_to = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_items'
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        unique_together = ['item', 'location', 'condition']

    def __str__(self):
        return f"{self.item.name} at {self.location.name}: {self.quantity} {self.item.unit}"


class DamageReport(models.Model):
    """Track damage incidents for returnable items"""
    stock = models.ForeignKey(
        Stock, on_delete=models.CASCADE, related_name='damage_reports')
    reported_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True)

    description = models.TextField()
    photo = models.ImageField(
        upload_to='damage_reports/', null=True, blank=True)

    is_repairable = models.BooleanField(default=True)
    estimated_repair_cost = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True)

    last_assigned_to = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='damage_incidents'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Damage Report #{self.id} - {self.stock.item.name}"
