from rest_framework import serializers
from .models import (
    Supplier, PurchaseOrder, PurchaseOrderItem,
    GoodsReceivedNote, GoodsReceivedNoteItem,
    Invoice, Payment
)


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = [
            'id', 'name', 'supplier_code', 'contact_person',
            'email', 'phone', 'address', 'payment_terms',
            'credit_limit', 'is_active', 'rating',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source='item.name', read_only=True)
    item_code = serializers.CharField(source='item.item_code', read_only=True)

    class Meta:
        model = PurchaseOrderItem
        fields = [
            'id', 'item', 'item_name', 'item_code',
            'description', 'quantity', 'unit_price',
            'line_total', 'quantity_received'
        ]
        read_only_fields = ['id', 'line_total', 'quantity_received']


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(
        source='supplier.name', read_only=True)
    delivery_location_name = serializers.CharField(
        source='delivery_location.name', read_only=True)
    requested_by_name = serializers.CharField(
        source='requested_by.get_full_name', read_only=True)
    approved_by_name = serializers.CharField(
        source='approved_by.get_full_name', read_only=True)
    items = PurchaseOrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            'id', 'lpo_number', 'supplier', 'supplier_name',
            'requested_by', 'requested_by_name', 'requested_date',
            'approved_by', 'approved_by_name', 'approved_date',
            'delivery_location', 'delivery_location_name',
            'expected_delivery_date', 'actual_delivery_date',
            'subtotal', 'tax_amount', 'total_amount',
            'status', 'notes', 'items',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'lpo_number', 'subtotal', 'tax_amount',
            'total_amount', 'created_at', 'updated_at'
        ]


class GoodsReceivedNoteItemSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(
        source='po_item.item.name', read_only=True)

    class Meta:
        model = GoodsReceivedNoteItem
        fields = [
            'id', 'po_item', 'item_name',
            'quantity_received', 'condition', 'notes'
        ]


class GoodsReceivedNoteSerializer(serializers.ModelSerializer):
    purchase_order_number = serializers.CharField(
        source='purchase_order.lpo_number', read_only=True)
    received_by_name = serializers.CharField(
        source='received_by.get_full_name', read_only=True)
    items = GoodsReceivedNoteItemSerializer(many=True, read_only=True)

    class Meta:
        model = GoodsReceivedNote
        fields = [
            'id', 'grn_number', 'purchase_order', 'purchase_order_number',
            'received_by', 'received_by_name', 'received_date',
            'delivery_note_number', 'vehicle_number',
            'notes', 'items', 'created_at'
        ]
        read_only_fields = ['id', 'grn_number', 'created_at']


class InvoiceSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(
        source='supplier.name', read_only=True)
    purchase_order_number = serializers.CharField(
        source='purchase_order.lpo_number', read_only=True)
    balance_due = serializers.ReadOnlyField()

    class Meta:
        model = Invoice
        fields = [
            'id', 'invoice_number', 'supplier_invoice_number',
            'purchase_order', 'purchase_order_number',
            'supplier', 'supplier_name',
            'invoice_date', 'due_date',
            'subtotal', 'tax_amount', 'total_amount',
            'amount_paid', 'balance_due',
            'status', 'document', 'notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'invoice_number',
                            'amount_paid', 'created_at', 'updated_at']


class PaymentSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(
        source='supplier.name', read_only=True)
    invoice_number = serializers.CharField(
        source='invoice.invoice_number', read_only=True)
    paid_by_name = serializers.CharField(
        source='paid_by.get_full_name', read_only=True)

    class Meta:
        model = Payment
        fields = [
            'id', 'payment_number', 'invoice', 'invoice_number',
            'supplier', 'supplier_name',
            'amount', 'payment_date', 'payment_method',
            'reference_number', 'paid_by', 'paid_by_name',
            'notes', 'created_at'
        ]
        read_only_fields = ['id', 'payment_number', 'created_at']


class GoodsReceivedNoteItemSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source='item.name', read_only=True)
    item_code = serializers.CharField(source='item.item_code', read_only=True)
    item_unit = serializers.CharField(source='item.unit', read_only=True)
    line_total = serializers.ReadOnlyField()

    class Meta:
        model = GoodsReceivedNoteItem
        fields = [
            'id', 'item', 'item_name', 'item_code', 'item_unit',
            'ordered_quantity', 'received_quantity', 'condition',
            'unit_price', 'line_total', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class GoodsReceivedNoteSerializer(serializers.ModelSerializer):
    received_by_name = serializers.CharField(
        source='received_by.get_full_name', read_only=True
    )
    receiving_location_name = serializers.CharField(
        source='receiving_location.name', read_only=True
    )
    items = GoodsReceivedNoteItemSerializer(many=True, read_only=True)
    total_items = serializers.SerializerMethodField()
    total_value = serializers.SerializerMethodField()

    class Meta:
        model = GoodsReceivedNote
        fields = [
            'id', 'grn_number', 'purchase_order', 'received_by', 'received_by_name',
            'received_date', 'receiving_location', 'receiving_location_name',
            'supplier_name', 'delivery_note_number', 'invoice_number',
            'vehicle_number', 'driver_name', 'driver_phone', 'status',
            'notes', 'attachments', 'items', 'total_items', 'total_value',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'grn_number', 'received_by', 'received_date',
            'created_at', 'updated_at'
        ]

    def get_total_items(self, obj):
        return obj.items.count()

    def get_total_value(self, obj):
        return sum(item.line_total for item in obj.items.all())


class CreateGoodsReceivedNoteSerializer(serializers.Serializer):
    """Serializer for creating a new GRN with items"""
    receiving_location = serializers.IntegerField()
    supplier_name = serializers.CharField(max_length=255)
    delivery_note_number = serializers.CharField(
        max_length=100, required=False, allow_blank=True)
    invoice_number = serializers.CharField(
        max_length=100, required=False, allow_blank=True)
    vehicle_number = serializers.CharField(
        max_length=50, required=False, allow_blank=True)
    driver_name = serializers.CharField(
        max_length=255, required=False, allow_blank=True)
    driver_phone = serializers.CharField(
        max_length=20, required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    items = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        help_text="List of items received"
    )

    def validate_items(self, value):
        """Validate items structure"""
        for item in value:
            if 'item' not in item:
                raise serializers.ValidationError(
                    "Each item must have an 'item' ID")
            if 'received_quantity' not in item:
                raise serializers.ValidationError(
                    "Each item must have 'received_quantity'")
            if float(item['received_quantity']) <= 0:
                raise serializers.ValidationError(
                    "Received quantity must be greater than 0")
        return value
