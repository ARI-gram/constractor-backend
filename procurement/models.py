from django.db import models
from django.core.validators import MinValueValidator
from accounts.models import Company, User
from inventory.models import Item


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

    # Payment Terms
    payment_terms = models.CharField(
        max_length=100, blank=True, help_text="e.g., Net 30, Cash on Delivery")
    credit_limit = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    # Status
    is_active = models.BooleanField(default=True)
    rating = models.IntegerField(default=0, validators=[
                                 MinValueValidator(0)], help_text="Supplier rating 1-5")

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

    # Requesting Info
    requested_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='requested_pos')
    requested_date = models.DateField(auto_now_add=True)

    # Approval
    approved_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_pos')
    approved_date = models.DateTimeField(null=True, blank=True)

    # Delivery
    delivery_location = models.ForeignKey(
        'sites.Location', on_delete=models.PROTECT)
    expected_delivery_date = models.DateField(null=True, blank=True)
    actual_delivery_date = models.DateField(null=True, blank=True)

    # Financial
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    # Status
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
        self.tax_amount = self.subtotal * 0.16  # 16% VAT (adjust as needed)
        self.total_amount = self.subtotal + self.tax_amount
        self.save()


class PurchaseOrderItem(models.Model):
    """Line items in Purchase Order"""
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name='items')
    item = models.ForeignKey(Item, on_delete=models.PROTECT)

    description = models.CharField(max_length=500, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, validators=[
                                   MinValueValidator(0.01)])
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    line_total = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    # Receiving tracking
    quantity_received = models.DecimalField(
        max_digits=10, decimal_places=2, default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def save(self, *args, **kwargs):
        self.line_total = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        # Update PO totals
        self.purchase_order.calculate_totals()

    def __str__(self):
        return f"{self.purchase_order.lpo_number} - {self.item.name}"


class GoodsReceivedNote(models.Model):
    """GRN - Record of goods received"""
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='grns')
    grn_number = models.CharField(max_length=50, unique=True)
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.PROTECT, related_name='grns')

    received_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='received_grns')
    received_date = models.DateTimeField(auto_now_add=True)

    delivery_note_number = models.CharField(max_length=100, blank=True)
    vehicle_number = models.CharField(max_length=50, blank=True)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.grn_number} - {self.purchase_order.lpo_number}"


class GoodsReceivedNoteItem(models.Model):
    """Items received in GRN"""
    CONDITION_CHOICES = [
        ('good', 'Good'),
        ('damaged', 'Damaged'),
        ('rejected', 'Rejected'),
    ]

    grn = models.ForeignKey(
        GoodsReceivedNote, on_delete=models.CASCADE, related_name='items')
    po_item = models.ForeignKey(PurchaseOrderItem, on_delete=models.PROTECT)

    quantity_received = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    condition = models.CharField(
        max_length=20, choices=CONDITION_CHOICES, default='good')
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update PO item received quantity
        self.po_item.quantity_received += self.quantity_received
        self.po_item.save()

    def __str__(self):
        return f"{self.grn.grn_number} - {self.po_item.item.name}"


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
    supplier_invoice_number = models.CharField(
        max_length=100, help_text="Supplier's invoice number")

    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.PROTECT, related_name='invoices')
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name='invoices')

    invoice_date = models.DateField()
    due_date = models.DateField()

    # Amounts
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    tax_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending')

    # Document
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

    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[
                                 MinValueValidator(0.01)])
    payment_date = models.DateField()
    payment_method = models.CharField(
        max_length=20, choices=PAYMENT_METHOD_CHOICES)

    reference_number = models.CharField(
        max_length=100, blank=True, help_text="Cheque/Transfer reference")

    paid_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='made_payments')
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-payment_date']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update invoice paid amount
        total_paid = self.invoice.payments.aggregate(
            models.Sum('amount'))['amount__sum'] or 0
        self.invoice.amount_paid = total_paid
        if self.invoice.amount_paid >= self.invoice.total_amount:
            self.invoice.status = 'paid'
        self.invoice.save()

    def __str__(self):
        return f"{self.payment_number} - KES {self.amount}"
