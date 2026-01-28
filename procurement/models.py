from django.db import models
from django.core.validators import MinValueValidator
from accounts.models import Company, User
from inventory.models import Item, Stock
from sites.models import Location


class Supplier(models.Model):
    """Suppliers/Vendors database"""
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='suppliers')
    name = models.CharField(max_length=255)
    supplier_code = models.CharField(max_length=50, unique=True)
    contact_person = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    payment_terms = models.CharField(
        max_length=100, blank=True, help_text="e.g., Net 30, Cash on Delivery")
    credit_limit = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    is_active = models.BooleanField(default=True)
    rating = models.IntegerField(
        default=0, validators=[MinValueValidator(0)],
        help_text="Supplier rating 1-5")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        unique_together = ['company', 'supplier_code']

    def __str__(self):
        return f"{self.supplier_code} - {self.name}"


class PurchaseOrder(models.Model):
    """Local Purchase Order (LPO)"""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending_approval', 'Pending Approval'),
        ('approved', 'Approved'),
        ('sent', 'Sent to Supplier'),
        ('partially_received', 'Partially Received'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='purchase_orders')
    lpo_number = models.CharField(max_length=50, unique=True)
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name='purchase_orders')

    requested_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='requested_pos')
    requested_date = models.DateField(auto_now_add=True)

    approved_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='approved_pos')
    approved_date = models.DateTimeField(null=True, blank=True)

    delivery_location = models.ForeignKey(
        'sites.Location', on_delete=models.PROTECT)
    expected_delivery_date = models.DateField(null=True, blank=True)
    actual_delivery_date = models.DateField(null=True, blank=True)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    status = models.CharField(
        max_length=30, choices=STATUS_CHOICES, default='draft')
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.lpo_number} - {self.supplier.name}"

    def calculate_totals(self):
        """Calculate order totals from line items"""
        items = self.items.all()
        self.subtotal = sum(item.line_total for item in items)
        self.tax_amount = self.subtotal * 0.16
        self.total_amount = self.subtotal + self.tax_amount
        self.save()


class PurchaseOrderItem(models.Model):
    """Line items in Purchase Order"""
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name='items')
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    description = models.CharField(max_length=500, blank=True)
    quantity = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    line_total = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)
    quantity_received = models.DecimalField(
        max_digits=10, decimal_places=2, default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def save(self, *args, **kwargs):
        self.line_total = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        self.purchase_order.calculate_totals()

    def __str__(self):
        return f"{self.purchase_order.lpo_number} - {self.item.name}"


class GoodsReceivedNote(models.Model):
    """Track goods received from suppliers"""
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='goods_received_notes'
    )

    grn_number = models.CharField(max_length=50, unique=True, editable=False)
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='goods_received_notes'
    )

    received_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='goods_received'
    )
    received_date = models.DateTimeField(auto_now_add=True)
    receiving_location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name='goods_received'
    )

    supplier_name = models.CharField(max_length=255)
    delivery_note_number = models.CharField(max_length=100, blank=True)
    invoice_number = models.CharField(max_length=100, blank=True)
    vehicle_number = models.CharField(max_length=50, blank=True)
    driver_name = models.CharField(max_length=255, blank=True)
    driver_phone = models.CharField(max_length=20, blank=True)

    status = models.CharField(
        max_length=20,
        choices=[
            ('draft', 'Draft'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        default='draft'
    )

    notes = models.TextField(blank=True)
    attachments = models.FileField(
        upload_to='grn_attachments/', null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Goods Received Note'
        verbose_name_plural = 'Goods Received Notes'

    def __str__(self):
        return f"GRN-{self.grn_number} - {self.supplier_name}"

    def save(self, *args, **kwargs):
        if not self.grn_number:
            from django.utils import timezone
            date_str = timezone.now().strftime('%Y%m%d')
            last_grn = GoodsReceivedNote.objects.filter(
                grn_number__startswith=f'GRN-{date_str}'
            ).order_by('-grn_number').first()

            if last_grn:
                last_num = int(last_grn.grn_number.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1

            self.grn_number = f'GRN-{date_str}-{new_num:04d}'

        super().save(*args, **kwargs)


class GoodsReceivedNoteItem(models.Model):
    """Individual items in a GRN"""
    grn = models.ForeignKey(
        GoodsReceivedNote, on_delete=models.CASCADE, related_name='items'
    )
    item = models.ForeignKey(Item, on_delete=models.CASCADE)

    ordered_quantity = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    received_quantity = models.DecimalField(max_digits=10, decimal_places=2)

    condition = models.CharField(
        max_length=20,
        choices=[
            ('good', 'Good/Accepted'),
            ('damaged', 'Damaged'),
            ('rejected', 'Rejected'),
        ],
        default='good'
    )

    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, default=0)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.item.name} - {self.received_quantity} {self.item.unit}"

    @property
    def line_total(self):
        return self.received_quantity * self.unit_price

    def save(self, *args, **kwargs):
        is_new = not self.pk
        super().save(*args, **kwargs)

        # Auto-update stock when GRN is completed
        if self.grn.status == 'completed' and self.condition == 'good':
            self._update_stock()

    def _update_stock(self):
        """Add received goods to stock"""
        from django.db import transaction

        with transaction.atomic():
            stock, created = Stock.objects.get_or_create(
                item=self.item,
                location=self.grn.receiving_location,
                condition='good',
                defaults={'quantity': 0}
            )

            stock.quantity += self.received_quantity
            stock.save()


class Invoice(models.Model):
    """Supplier invoices"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='invoices')
    invoice_number = models.CharField(max_length=100)
    supplier_invoice_number = models.CharField(max_length=100)
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.PROTECT, related_name='invoices')
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name='invoices')

    invoice_date = models.DateField()
    due_date = models.DateField()

    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    tax_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending')
    document = models.FileField(upload_to='invoices/', null=True, blank=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-invoice_date']
        unique_together = ['company', 'supplier_invoice_number']

    def __str__(self):
        return f"{self.invoice_number} - {self.supplier.name}"

    @property
    def balance_due(self):
        return self.total_amount - self.amount_paid


class Payment(models.Model):
    """Payments made to suppliers"""
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bank_transfer', 'Bank Transfer'),
        ('cheque', 'Cheque'),
        ('mobile_money', 'Mobile Money'),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='payments')
    payment_number = models.CharField(max_length=50, unique=True)
    invoice = models.ForeignKey(
        Invoice, on_delete=models.PROTECT, related_name='payments')
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name='payments')

    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    payment_date = models.DateField()
    payment_method = models.CharField(
        max_length=20, choices=PAYMENT_METHOD_CHOICES)
    reference_number = models.CharField(max_length=100, blank=True)

    paid_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='made_payments')
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-payment_date']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        # Update invoice
        total_paid = self.invoice.payments.aggregate(
            models.Sum('amount'))['amount__sum'] or 0
        self.invoice.amount_paid = total_paid

        if self.invoice.amount_paid >= self.invoice.total_amount:
            self.invoice.status = 'paid'

        self.invoice.save()

    def __str__(self):
        return f"{self.payment_number} - KES {self.amount}"
