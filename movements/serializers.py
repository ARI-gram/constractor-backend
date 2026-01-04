from rest_framework import serializers
from .models import StockMovement, MovementLog


class StockMovementSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source='item.name', read_only=True)
    item_code = serializers.CharField(source='item.item_code', read_only=True)
    from_location_name = serializers.CharField(
        source='from_location.name', read_only=True)
    to_location_name = serializers.CharField(
        source='to_location.name', read_only=True)

    requested_by_name = serializers.CharField(
        source='requested_by.get_full_name', read_only=True)
    approved_by_name = serializers.SerializerMethodField()
    dispatched_by_name = serializers.SerializerMethodField()
    delivered_by_name = serializers.SerializerMethodField()
    received_by_name = serializers.SerializerMethodField()

    class Meta:
        model = StockMovement
        fields = [
            'id', 'movement_id', 'item', 'item_name', 'item_code',
            'quantity', 'from_location', 'from_location_name',
            'to_location', 'to_location_name', 'status',

            # Request
            'requested_by', 'requested_by_name', 'requested_at', 'request_reason',

            # Approval
            'approved_by', 'approved_by_name', 'approved_at', 'approval_notes',

            # Dispatch
            'dispatched_by', 'dispatched_by_name', 'dispatched_at', 'delivery_method',

            # Delivery
            'delivered_by', 'delivered_by_name', 'delivered_at',
            'delivery_signature', 'delivery_photo', 'delivery_note_number',

            # Receiving
            'received_by', 'received_by_name', 'received_at',
            'received_quantity', 'condition_on_arrival', 'receiving_notes',

            # Flags
            'is_flagged', 'flag_reason', 'flagged_by', 'flagged_at',

            # Audit
            'is_locked', 'completed_at', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'movement_id', 'is_locked', 'completed_at',
            'created_at', 'updated_at'
        ]

    def get_approved_by_name(self, obj):
        return obj.approved_by.get_full_name() if obj.approved_by else None

    def get_dispatched_by_name(self, obj):
        return obj.dispatched_by.get_full_name() if obj.dispatched_by else None

    def get_delivered_by_name(self, obj):
        return obj.delivered_by.get_full_name() if obj.delivered_by else None

    def get_received_by_name(self, obj):
        return obj.received_by.get_full_name() if obj.received_by else None


class MovementRequestSerializer(serializers.Serializer):
    """Simplified serializer for creating new movement requests"""
    item = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
    from_location = serializers.IntegerField()
    to_location = serializers.IntegerField()
    request_reason = serializers.CharField(required=False, allow_blank=True)


class MovementLogSerializer(serializers.ModelSerializer):
    performed_by_name = serializers.CharField(
        source='performed_by.get_full_name', read_only=True)

    class Meta:
        model = MovementLog
        fields = [
            'id', 'movement', 'action', 'performed_by',
            'performed_by_name', 'timestamp', 'notes', 'data_snapshot'
        ]
        read_only_fields = ['id', 'timestamp']
