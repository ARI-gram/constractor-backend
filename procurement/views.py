from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from .models import Supplier, PurchaseOrder, Invoice, Payment
from .serializers import (
    SupplierSerializer, PurchaseOrderSerializer,
    InvoiceSerializer, PaymentSerializer
)

# Suppliers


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
