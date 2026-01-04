from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db import transaction
from .models import StockMovement, MovementLog
from inventory.models import Stock
from .serializers import (
    StockMovementSerializer, MovementRequestSerializer, MovementLogSerializer
)


class MovementListView(generics.ListAPIView):
    """List all movements for company"""
    permission_classes = [IsAuthenticated]
    serializer_class = StockMovementSerializer
    filterset_fields = ['status', 'from_location', 'to_location', 'item']
    pagination_class = None  # Disable pagination

    def get_queryset(self):
        return StockMovement.objects.filter(
            company=self.request.user.company
        ).select_related(
            'item', 'from_location', 'to_location',
            'requested_by', 'approved_by', 'dispatched_by',
            'delivered_by', 'received_by'
        )


class MovementDetailView(generics.RetrieveAPIView):
    """Get details of specific movement"""
    permission_classes = [IsAuthenticated]
    serializer_class = StockMovementSerializer

    def get_queryset(self):
        return StockMovement.objects.filter(company=self.request.user.company)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def request_movement(request):
    """Create new movement request (Step 1)"""
    serializer = MovementRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    with transaction.atomic():
        movement = StockMovement.objects.create(
            company=request.user.company,
            item_id=serializer.validated_data['item'],
            quantity=serializer.validated_data['quantity'],
            from_location_id=serializer.validated_data['from_location'],
            to_location_id=serializer.validated_data['to_location'],
            requested_by=request.user,
            request_reason=serializer.validated_data.get('request_reason', ''),
            status='requested'
        )

        # Log action
        MovementLog.objects.create(
            movement=movement,
            action='REQUESTED',
            performed_by=request.user,
            notes=f"Movement requested: {movement.quantity} {movement.item.unit}"
        )

    return Response(
        StockMovementSerializer(movement).data,
        status=status.HTTP_201_CREATED
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def approve_movement(request, pk):
    """Approve movement request (Step 2)"""
    try:
        movement = StockMovement.objects.get(
            pk=pk,
            company=request.user.company,
            status='requested'
        )
    except StockMovement.DoesNotExist:
        return Response(
            {'error': 'Movement not found or already processed'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Check permission
    if not request.user.can_approve_requests:
        return Response(
            {'error': 'You do not have permission to approve requests'},
            status=status.HTTP_403_FORBIDDEN
        )

    with transaction.atomic():
        movement.status = 'approved'
        movement.approved_by = request.user
        movement.approved_at = timezone.now()
        movement.approval_notes = request.data.get('notes', '')
        movement.save()

        # Log action
        MovementLog.objects.create(
            movement=movement,
            action='APPROVED',
            performed_by=request.user,
            notes=movement.approval_notes
        )

    return Response(StockMovementSerializer(movement).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reject_movement(request, pk):
    """Reject movement request"""
    try:
        movement = StockMovement.objects.get(
            pk=pk,
            company=request.user.company,
            status='requested'
        )
    except StockMovement.DoesNotExist:
        return Response(
            {'error': 'Movement not found or already processed'},
            status=status.HTTP_404_NOT_FOUND
        )

    if not request.user.can_approve_requests:
        return Response(
            {'error': 'You do not have permission to reject requests'},
            status=status.HTTP_403_FORBIDDEN
        )

    with transaction.atomic():
        movement.status = 'rejected'
        movement.approved_by = request.user
        movement.approved_at = timezone.now()
        movement.approval_notes = request.data.get('notes', 'Request rejected')
        movement.save()

        MovementLog.objects.create(
            movement=movement,
            action='REJECTED',
            performed_by=request.user,
            notes=movement.approval_notes
        )

    return Response(StockMovementSerializer(movement).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def dispatch_movement(request, pk):
    """Dispatch approved movement (Step 3)"""
    try:
        movement = StockMovement.objects.get(
            pk=pk,
            company=request.user.company,
            status='approved'
        )
    except StockMovement.DoesNotExist:
        return Response(
            {'error': 'Movement not found or not approved'},
            status=status.HTTP_404_NOT_FOUND
        )

    if not request.user.can_dispatch:
        return Response(
            {'error': 'You do not have permission to dispatch items'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Check stock availability
    stock = Stock.objects.filter(
        item=movement.item,
        location=movement.from_location,
        condition='good'
    ).first()

    if not stock or stock.quantity < movement.quantity:
        return Response(
            {'error': 'Insufficient stock at source location'},
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():
        # Update stock
        stock.quantity -= movement.quantity
        stock.save()

        # Update movement
        movement.status = 'dispatched'
        movement.dispatched_by = request.user
        movement.dispatched_at = timezone.now()
        movement.delivery_method = request.data.get(
            'delivery_method', 'company_vehicle')
        movement.save()

        MovementLog.objects.create(
            movement=movement,
            action='DISPATCHED',
            performed_by=request.user,
            notes=f"Dispatched via {movement.delivery_method}"
        )

    return Response(StockMovementSerializer(movement).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def receive_movement(request, pk):
    """Receive dispatched movement (Step 4)"""
    try:
        movement = StockMovement.objects.get(
            pk=pk,
            company=request.user.company,
            status='dispatched'
        )
    except StockMovement.DoesNotExist:
        return Response(
            {'error': 'Movement not found or not dispatched'},
            status=status.HTTP_404_NOT_FOUND
        )

    received_qty = float(request.data.get(
        'received_quantity', movement.quantity))
    condition = request.data.get('condition_on_arrival', 'good')

    with transaction.atomic():
        # Add to destination stock
        stock, created = Stock.objects.get_or_create(
            item=movement.item,
            location=movement.to_location,
            condition=condition,
            defaults={'quantity': 0}
        )
        stock.quantity += received_qty
        stock.save()

        # Update movement
        movement.status = 'received' if received_qty == float(
            movement.quantity) else 'partially_received'
        movement.received_by = request.user
        movement.received_at = timezone.now()
        movement.received_quantity = received_qty
        movement.condition_on_arrival = condition
        movement.receiving_notes = request.data.get('notes', '')
        movement.save()

        MovementLog.objects.create(
            movement=movement,
            action='RECEIVED',
            performed_by=request.user,
            notes=f"Received {received_qty} {movement.item.unit} in {condition} condition"
        )

    return Response(StockMovementSerializer(movement).data)


class MovementLogListView(generics.ListAPIView):
    """Get audit log for movement"""
    permission_classes = [IsAuthenticated]
    serializer_class = MovementLogSerializer

    def get_queryset(self):
        movement_id = self.kwargs.get('movement_id')
        return MovementLog.objects.filter(
            movement_id=movement_id,
            movement__company=self.request.user.company
        ).select_related('performed_by')
