from django.db import models
from django.core.exceptions import ValidationError
from accounts.models import Company, User
from inventory.models import Item
from sites.models import Location


class StockMovement(models.Model):
    """Complete chain-of-custody tracking for all stock movements"""

    STATUS_CHOICES = [
        ('requested', 'Requested'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('dispatched', 'Dispatched'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('received', 'Received'),
        ('partially_received', 'Partially Received'),
        ('returned', 'Returned'),
        ('flagged', 'Flagged'),
        ('cancelled', 'Cancelled'),
    ]

    DELIVERY_METHOD_CHOICES = [
        ('company_vehicle', 'Company Vehicle'),
        ('hired_transport', 'Hired Transport'),
        ('manual_pickup', 'Manual Pickup'),
    ]

    # Basic Info
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='movements')
    movement_id = models.CharField(max_length=50, unique=True)
    item = models.ForeignKey(
        Item, on_delete=models.PROTECT, related_name='movements')
    quantity = models.DecimalField(max_digits=10, decimal_places=2)

    from_location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT,
        related_name='outgoing_movements'
    )
    to_location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT,
        related_name='incoming_movements'
    )

    status = models.CharField(
        max_length=30, choices=STATUS_CHOICES, default='requested')

    # Step 1: Request
    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='requested_movements'
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    request_reason = models.TextField(blank=True)

    # Step 2: Approval
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_movements'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_notes = models.TextField(blank=True)

    # Step 3: Dispatch
    dispatched_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dispatched_movements'
    )
    dispatched_at = models.DateTimeField(null=True, blank=True)
    delivery_method = models.CharField(
        max_length=30,
        choices=DELIVERY_METHOD_CHOICES,
        blank=True
    )

    # Step 4: Delivery
    delivered_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='delivered_movements'
    )
    delivered_at = models.DateTimeField(null=True, blank=True)
    delivery_signature = models.ImageField(
        upload_to='delivery_signatures/',
        null=True,
        blank=True
    )
    delivery_photo = models.ImageField(
        upload_to='delivery_photos/',
        null=True,
        blank=True
    )
    delivery_note_number = models.CharField(max_length=100, blank=True)

    # Step 5: Receiving
    received_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_movements'
    )
    received_at = models.DateTimeField(null=True, blank=True)
    received_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    CONDITION_ON_ARRIVAL_CHOICES = [
        ('good', 'Good'),
        ('damaged', 'Damaged'),
        ('missing_items', 'Missing Items'),
    ]
    condition_on_arrival = models.CharField(
        max_length=20,
        choices=CONDITION_ON_ARRIVAL_CHOICES,
        blank=True
    )
    receiving_notes = models.TextField(blank=True)

    # Flags and Issues
    is_flagged = models.BooleanField(default=False)
    flag_reason = models.TextField(blank=True)
    flagged_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='flagged_movements'
    )
    flagged_at = models.DateTimeField(null=True, blank=True)

    # Audit Trail (immutable after completion)
    is_locked = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['company', 'status']),
            models.Index(fields=['movement_id']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        return f"{self.movement_id}: {self.item.name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        # Generate movement ID if new
        if not self.movement_id:
            from django.utils import timezone
            timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
            self.movement_id = f"MOV-{timestamp}-{self.id or 'NEW'}"

        # Lock after receiving
        if self.status == 'received' and not self.is_locked:
            self.is_locked = True
            from django.utils import timezone
            self.completed_at = timezone.now()

        super().save(*args, **kwargs)

    def clean(self):
        # Prevent edits to locked movements
        if self.is_locked and self.pk:
            raise ValidationError(
                "Cannot modify a locked movement. Create a new movement instead.")

        # Validate status transitions
        if self.pk:
            old_status = StockMovement.objects.get(pk=self.pk).status
            valid_transitions = {
                'requested': ['approved', 'rejected', 'cancelled'],
                'approved': ['dispatched', 'cancelled'],
                'dispatched': ['in_transit', 'delivered'],
                'in_transit': ['delivered'],
                'delivered': ['received', 'partially_received', 'flagged'],
            }

            if old_status in valid_transitions:
                if self.status not in valid_transitions[old_status]:
                    raise ValidationError(
                        f"Invalid status transition from {old_status} to {self.status}"
                    )


class MovementLog(models.Model):
    """Immutable audit log for all movement actions"""
    movement = models.ForeignKey(
        StockMovement,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    action = models.CharField(max_length=50)
    performed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    # Store snapshot of important data
    data_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.movement.movement_id}: {self.action} at {self.timestamp}"
