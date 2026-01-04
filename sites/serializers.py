from rest_framework import serializers
from .models import Location


class LocationSerializer(serializers.ModelSerializer):
    total_items = serializers.ReadOnlyField()
    total_stock_value = serializers.ReadOnlyField()

    class Meta:
        model = Location
        fields = [
            'id', 'name', 'location_type', 'address',
            'contact_person', 'contact_phone', 'status',
            'total_items', 'total_stock_value',
            'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
