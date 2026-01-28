from django.contrib import admin
from .models import (
    Supplier, PurchaseOrder, PurchaseOrderItem,
    GoodsReceivedNote, GoodsReceivedNoteItem,
    Invoice, Payment
)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['supplier_code', 'name',
                    'contact_person', 'phone', 'is_active', 'rating']
    search_fields = ['name', 'supplier_code', 'contact_person', 'email']
    list_filter = ['is_active', 'rating', 'created_at']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('company', 'name', 'supplier_code', 'is_active', 'rating')
        }),
        ('Contact Details', {
            'fields': ('contact_person', 'email', 'phone', 'address')
        }),
        ('Payment Terms', {
            'fields': ('payment_terms', 'credit_limit')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 1
    readonly_fields = ['line_total']
    fields = ['item', 'description', 'quantity',
              'unit_price', 'line_total', 'quantity_received']


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ['lpo_number', 'supplier', 'status',
                    'total_amount', 'requested_date', 'expected_delivery_date']
    search_fields = ['lpo_number', 'supplier__name']
    list_filter = ['status', 'requested_date', 'expected_delivery_date']
    readonly_fields = ['lpo_number', 'subtotal', 'tax_amount',
                       'total_amount', 'created_at', 'updated_at']
    inlines = [PurchaseOrderItemInline]

    fieldsets = (
        ('Order Information', {
            'fields': ('company', 'lpo_number', 'supplier', 'status')
        }),
        ('Request Details', {
            'fields': ('requested_by', 'requested_date', 'approved_by', 'approved_date')
        }),
        ('Delivery', {
            'fields': ('delivery_location', 'expected_delivery_date', 'actual_delivery_date')
        }),
        ('Financial', {
            'fields': ('subtotal', 'tax_amount', 'total_amount'),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


class GoodsReceivedNoteItemInline(admin.TabularInline):
    model = GoodsReceivedNoteItem
    extra = 1
    readonly_fields = ['line_total']
    fields = ['item', 'ordered_quantity', 'received_quantity',
              'condition', 'unit_price', 'line_total', 'notes']


@admin.register(GoodsReceivedNote)
class GoodsReceivedNoteAdmin(admin.ModelAdmin):
    list_display = ['grn_number', 'supplier_name', 'receiving_location',
                    'status', 'received_date', 'received_by']
    search_fields = ['grn_number', 'supplier_name', 'delivery_note_number',
                     'invoice_number', 'vehicle_number']
    list_filter = ['status', 'received_date', 'receiving_location']
    readonly_fields = ['grn_number',
                       'received_date', 'created_at', 'updated_at']
    inlines = [GoodsReceivedNoteItemInline]

    fieldsets = (
        ('GRN Information', {
            'fields': ('company', 'grn_number', 'purchase_order', 'status')
        }),
        ('Receiving Details', {
            'fields': ('received_by', 'received_date', 'receiving_location')
        }),
        ('Supplier/Delivery Information', {
            'fields': ('supplier_name', 'delivery_note_number', 'invoice_number')
        }),
        ('Vehicle & Driver', {
            'fields': ('vehicle_number', 'driver_name', 'driver_phone'),
            'classes': ('collapse',)
        }),
        ('Additional Information', {
            'fields': ('notes', 'attachments'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        """Make certain fields readonly after GRN is completed"""
        readonly = list(self.readonly_fields)
        if obj and obj.status == 'completed':
            readonly.extend(
                ['receiving_location', 'supplier_name', 'purchase_order'])
        return readonly


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'supplier_invoice_number', 'supplier',
                    'invoice_date', 'due_date', 'total_amount', 'amount_paid',
                    'status']
    search_fields = ['invoice_number',
                     'supplier_invoice_number', 'supplier__name']
    list_filter = ['status', 'invoice_date', 'due_date']
    readonly_fields = ['invoice_number', 'amount_paid', 'balance_due',
                       'created_at', 'updated_at']

    fieldsets = (
        ('Invoice Information', {
            'fields': ('company', 'invoice_number', 'supplier_invoice_number',
                       'purchase_order', 'supplier')
        }),
        ('Dates', {
            'fields': ('invoice_date', 'due_date')
        }),
        ('Financial', {
            'fields': ('subtotal', 'tax_amount', 'total_amount',
                       'amount_paid', 'balance_due', 'status')
        }),
        ('Documents', {
            'fields': ('document',),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def balance_due(self, obj):
        return f"KES {obj.balance_due:,.2f}"
    balance_due.short_description = 'Balance Due'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['payment_number', 'invoice', 'supplier',
                    'amount', 'payment_date', 'payment_method', 'paid_by']
    search_fields = ['payment_number',
                     'reference_number', 'invoice__invoice_number']
    list_filter = ['payment_method', 'payment_date']
    readonly_fields = ['payment_number', 'created_at']

    fieldsets = (
        ('Payment Information', {
            'fields': ('company', 'payment_number', 'invoice', 'supplier')
        }),
        ('Payment Details', {
            'fields': ('amount', 'payment_date', 'payment_method',
                       'reference_number', 'paid_by')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Timestamp', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
