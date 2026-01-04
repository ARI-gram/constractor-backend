from rest_framework import generics, filters, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from .models import Item, Stock, DamageReport
from .serializers import (
    ItemSerializer, StockSerializer, DamageReportSerializer,
    StockAdjustmentSerializer
)


class ItemListCreateView(generics.ListCreateAPIView):
    """List all items or create new item"""
    permission_classes = [IsAuthenticated]
    serializer_class = ItemSerializer
    filter_backends = [filters.SearchFilter,
                       filters.OrderingFilter, DjangoFilterBackend]
    search_fields = ['name', 'item_code', 'description']
    ordering_fields = ['name', 'created_at', 'item_type']
    filterset_fields = ['item_type', 'is_active']
    pagination_class = None  # Disable pagination

    def get_queryset(self):
        return Item.objects.filter(company=self.request.user.company)

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company)


class ItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Get, update or delete specific item"""
    permission_classes = [IsAuthenticated]
    serializer_class = ItemSerializer

    def get_queryset(self):
        return Item.objects.filter(company=self.request.user.company)


class StockListView(generics.ListAPIView):
    """List all stock across locations"""
    permission_classes = [IsAuthenticated]
    serializer_class = StockSerializer
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['item__name', 'item__item_code', 'location__name']
    filterset_fields = ['location', 'condition', 'item__item_type']
    pagination_class = None  # Disable pagination

    def get_queryset(self):
        return Stock.objects.filter(
            item__company=self.request.user.company
        ).select_related('item', 'location', 'assigned_to')


class StockByLocationView(generics.ListAPIView):
    """Get stock for specific location"""
    permission_classes = [IsAuthenticated]
    serializer_class = StockSerializer

    def get_queryset(self):
        location_id = self.kwargs.get('location_id')
        return Stock.objects.filter(
            location_id=location_id,
            item__company=self.request.user.company
        ).select_related('item', 'location', 'assigned_to')


class DamageReportListCreateView(generics.ListCreateAPIView):
    """List damage reports or create new report"""
    permission_classes = [IsAuthenticated]
    serializer_class = DamageReportSerializer

    def get_queryset(self):
        return DamageReport.objects.filter(
            stock__item__company=self.request.user.company
        ).select_related('stock', 'reported_by', 'last_assigned_to')

    def perform_create(self, serializer):
        serializer.save(reported_by=self.request.user)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def adjust_stock(request):
    """Adjust stock levels (add, remove, or set quantity)"""
    serializer = StockAdjustmentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    data = serializer.validated_data

    # Verify item belongs to user's company
    try:
        item = Item.objects.get(
            id=data['item'],
            company=request.user.company
        )
    except Item.DoesNotExist:
        return Response(
            {'error': 'Item not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Verify location belongs to user's company
    from sites.models import Location
    try:
        location = Location.objects.get(
            id=data['location'],
            company=request.user.company
        )
    except Location.DoesNotExist:
        return Response(
            {'error': 'Location not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    with transaction.atomic():
        # Get or create stock record
        stock, created = Stock.objects.get_or_create(
            item=item,
            location=location,
            condition=data['condition'],
            defaults={'quantity': 0}
        )

        # Apply adjustment
        if data['adjustment_type'] == 'add':
            stock.quantity += data['quantity']
        elif data['adjustment_type'] == 'remove':
            if stock.quantity < data['quantity']:
                return Response(
                    {'error': 'Insufficient stock'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            stock.quantity -= data['quantity']
        elif data['adjustment_type'] == 'set':
            stock.quantity = data['quantity']

        stock.save()

        # Log the adjustment (you can create a StockAdjustmentLog model later)
        # For now, just return the updated stock

    return Response(
        StockSerializer(stock).data,
        status=status.HTTP_200_OK
    )
