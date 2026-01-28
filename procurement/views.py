from rest_framework import generics, filters, status, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction

from sites.models import Location
from inventory.models import Item, Stock
from .models import (
    Supplier, PurchaseOrder, Invoice, Payment,
    GoodsReceivedNote, GoodsReceivedNoteItem
)
from .serializers import (
    SupplierSerializer, PurchaseOrderSerializer,
    InvoiceSerializer, PaymentSerializer,
    GoodsReceivedNoteSerializer, CreateGoodsReceivedNoteSerializer
)


class SupplierListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SupplierSerializer
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['name', 'supplier_code', 'contact_person']
    filterset_fields = ['is_active']
    pagination_class = None

    def get_queryset(self):
        return Supplier.objects.filter(company=self.request.user.company)

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company)


class SupplierDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SupplierSerializer

    def get_queryset(self):
        return Supplier.objects.filter(company=self.request.user.company)


# Purchase Orders
class PurchaseOrderListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PurchaseOrderSerializer
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['lpo_number', 'supplier__name']
    filterset_fields = ['status', 'supplier']
    pagination_class = None

    def get_queryset(self):
        return PurchaseOrder.objects.filter(
            company=self.request.user.company
        ).select_related('supplier', 'delivery_location', 'requested_by', 'approved_by')

    def perform_create(self, serializer):
        # Generate LPO number
        last_po = PurchaseOrder.objects.filter(
            company=self.request.user.company
        ).order_by('-id').first()

        if last_po and last_po.lpo_number:
            last_num = int(last_po.lpo_number.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1

        lpo_number = f"LPO-{new_num:05d}"

        serializer.save(
            company=self.request.user.company,
            requested_by=self.request.user,
            lpo_number=lpo_number
        )


class PurchaseOrderDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PurchaseOrderSerializer

    def get_queryset(self):
        return PurchaseOrder.objects.filter(company=self.request.user.company)


# Invoices
class InvoiceListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = InvoiceSerializer
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['invoice_number', 'supplier_invoice_number']
    filterset_fields = ['status', 'supplier']
    pagination_class = None

    def get_queryset(self):
        return Invoice.objects.filter(company=self.request.user.company)

    def perform_create(self, serializer):
        # Generate invoice number
        last_inv = Invoice.objects.filter(
            company=self.request.user.company
        ).order_by('-id').first()

        if last_inv and last_inv.invoice_number:
            last_num = int(last_inv.invoice_number.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1

        invoice_number = f"INV-{new_num:05d}"

        serializer.save(
            company=self.request.user.company,
            invoice_number=invoice_number
        )


class InvoiceDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = InvoiceSerializer

    def get_queryset(self):
        return Invoice.objects.filter(company=self.request.user.company)


# Payments
class PaymentListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PaymentSerializer
    pagination_class = None

    def get_queryset(self):
        return Payment.objects.filter(company=self.request.user.company)

    def perform_create(self, serializer):
        # Generate payment number
        last_payment = Payment.objects.filter(
            company=self.request.user.company
        ).order_by('-id').first()

        if last_payment and last_payment.payment_number:
            last_num = int(last_payment.payment_number.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1

        payment_number = f"PAY-{new_num:05d}"

        serializer.save(
            company=self.request.user.company,
            paid_by=self.request.user,
            payment_number=payment_number
        )


class GoodsReceivedNoteListView(generics.ListAPIView):
    """List all GRNs for the company"""
    permission_classes = [IsAuthenticated]
    serializer_class = GoodsReceivedNoteSerializer
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['grn_number', 'supplier_name', 'delivery_note_number']
    filterset_fields = ['status', 'receiving_location']
    pagination_class = None

    def get_queryset(self):
        return GoodsReceivedNote.objects.filter(
            company=self.request.user.company
        ).select_related(
            'received_by', 'receiving_location'
        ).prefetch_related('items__item')


class GoodsReceivedNoteDetailView(generics.RetrieveAPIView):
    """Get specific GRN details"""
    permission_classes = [IsAuthenticated]
    serializer_class = GoodsReceivedNoteSerializer

    def get_queryset(self):
        return GoodsReceivedNote.objects.filter(
            company=self.request.user.company
        ).select_related(
            'received_by', 'receiving_location'
        ).prefetch_related('items__item')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_goods_received_note(request):
    """Create a new GRN and receive goods into warehouse"""
    # Check permission
    if not request.user.can_receive_goods:
        return Response(
            {'error': 'You do not have permission to receive goods'},
            status=status.HTTP_403_FORBIDDEN
        )

    serializer = CreateGoodsReceivedNoteSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    # Verify location exists and belongs to company
    try:
        location = Location.objects.get(
            id=data['receiving_location'],
            company=request.user.company,
            location_type='warehouse'  # Only warehouses can receive goods
        )
    except Location.DoesNotExist:
        return Response(
            {'error': 'Warehouse location not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    with transaction.atomic():
        # Create GRN
        grn = GoodsReceivedNote.objects.create(
            company=request.user.company,
            received_by=request.user,
            receiving_location=location,
            supplier_name=data['supplier_name'],
            delivery_note_number=data.get('delivery_note_number', ''),
            invoice_number=data.get('invoice_number', ''),
            vehicle_number=data.get('vehicle_number', ''),
            driver_name=data.get('driver_name', ''),
            driver_phone=data.get('driver_phone', ''),
            notes=data.get('notes', ''),
            status='draft'
        )

        # Create GRN items
        for item_data in data['items']:
            try:
                item = Item.objects.get(
                    id=item_data['item'],
                    company=request.user.company
                )
            except Item.DoesNotExist:
                raise serializers.ValidationError(
                    f"Item with ID {item_data['item']} not found"
                )

            GoodsReceivedNoteItem.objects.create(
                grn=grn,
                item=item,
                ordered_quantity=item_data.get('ordered_quantity', 0),
                received_quantity=item_data['received_quantity'],
                condition=item_data.get('condition', 'good'),
                unit_price=item_data.get('unit_price', item.unit_price),
                notes=item_data.get('notes', '')
            )

    return Response(
        GoodsReceivedNoteSerializer(grn).data,
        status=status.HTTP_201_CREATED
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def complete_goods_received_note(request, pk):
    """Complete GRN and add stock to warehouse"""
    if not request.user.can_receive_goods:
        return Response(
            {'error': 'You do not have permission to complete GRNs'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        grn = GoodsReceivedNote.objects.get(
            id=pk,
            company=request.user.company
        )
    except GoodsReceivedNote.DoesNotExist:
        return Response(
            {'error': 'GRN not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    if grn.status != 'draft':
        return Response(
            {'error': 'GRN is already completed or cancelled'},
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():
        # Mark as completed
        grn.status = 'completed'
        grn.save()

        # Trigger stock updates for all items
        for grn_item in grn.items.all():
            grn_item.save()  # This will call _update_stock()

    return Response(
        GoodsReceivedNoteSerializer(grn).data,
        status=status.HTTP_200_OK
    )
