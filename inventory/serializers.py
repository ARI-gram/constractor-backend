from rest_framework import serializers
from .models import Item, Stock, DamageReport


class ItemSerializer(serializers.ModelSerializer):
    total_stock = serializers.ReadOnlyField()
    unit_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, coerce_to_string=True
    )
    expected_consumption_rate = serializers.DecimalField(
        max_digits=10, decimal_places=2, allow_null=True, coerce_to_string=True
    )

    class Meta:
        model = Item
        fields = [
            'id', 'name', 'item_code', 'description', 'item_type', 'unit',
            'unit_price', 'expected_consumption_rate', 'requires_condition_check',
            'total_stock', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class StockSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source='item.name', read_only=True)
    item_code = serializers.CharField(source='item.item_code', read_only=True)
    location_name = serializers.CharField(
        source='location.name', read_only=True)
    assigned_to_name = serializers.SerializerMethodField()

    class Meta:
        model = Stock
        fields = [
            'id', 'item', 'item_name', 'item_code', 'location', 'location_name',
            'quantity', 'condition', 'assigned_to', 'assigned_to_name', 'updated_at'
        ]
        read_only_fields = ['id', 'updated_at']

    def get_assigned_to_name(self, obj):
        if obj.assigned_to:
            return obj.assigned_to.get_full_name()
        return None


class StockAdjustmentSerializer(serializers.Serializer):
    """Serializer for adjusting stock levels"""
    item = serializers.IntegerField()
    location = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
    adjustment_type = serializers.ChoiceField(choices=['add', 'remove', 'set'])
    condition = serializers.ChoiceField(
        choices=['good', 'damaged', 'under_repair', 'lost'], default='good'
    )
    reason = serializers.CharField(required=False, allow_blank=True)

    def validate_quantity(self, value):
        if value < 0:
            raise serializers.ValidationError("Quantity cannot be negative")
        return value


class DamageReportSerializer(serializers.ModelSerializer):
    reported_by_name = serializers.CharField(
        source='reported_by.get_full_name', read_only=True)
    item_name = serializers.CharField(source='stock.item.name', read_only=True)
    location_name = serializers.CharField(
        source='stock.location.name', read_only=True)

    class Meta:
        model = DamageReport
        fields = [
            'id', 'stock', 'item_name', 'location_name', 'reported_by',
            'reported_by_name', 'description', 'photo', 'is_repairable',
            'estimated_repair_cost', 'last_assigned_to', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
