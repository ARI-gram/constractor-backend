from django.contrib import admin
from .models import (
    Supplier, PurchaseOrder, PurchaseOrderItem,
    GoodsReceivedNote, GoodsReceivedNoteItem,
    Invoice, Payment
)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['supplier_code', 'name',
                    'contact_person', 'phone', 'is_active']
    search_fields = ['name', 'supplier_code', 'contact_person']
    list_filter = ['is_active', 'rating']


class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 1


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ['lpo_number', 'supplier',
                    'status', 'total_amount', 'requested_date']
    search_fields = ['lpo_number', 'supplier__name']
    list_filter = ['status', 'requested_date']
    inlines = [PurchaseOrderItemInline]


@admin.register(GoodsReceivedNote)
class GoodsReceivedNoteAdmin(admin.ModelAdmin):
    list_display = ['grn_number', 'purchase_order',
                    'received_by', 'received_date']
    search_fields = ['grn_number', 'purchase_order__lpo_number']


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'supplier',
                    'total_amount', 'status', 'due_date']
    search_fields = ['invoice_number',
                     'supplier_invoice_number', 'supplier__name']
    list_filter = ['status', 'invoice_date']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['payment_number', 'supplier',
                    'amount', 'payment_date', 'payment_method']
    search_fields = ['payment_number', 'reference_number']
    list_filter = ['payment_method', 'payment_date']
