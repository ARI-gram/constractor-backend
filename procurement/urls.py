from django.urls import path
from .views import (
    SupplierListCreateView,
    SupplierDetailView,
    PurchaseOrderListCreateView,
    PurchaseOrderDetailView,
    InvoiceListCreateView,
    InvoiceDetailView,
    PaymentListCreateView,
    # Add GRN views
    GoodsReceivedNoteListView,
    GoodsReceivedNoteDetailView,
    create_goods_received_note,
    complete_goods_received_note,
)

urlpatterns = [
    path('suppliers/', SupplierListCreateView.as_view(), name='supplier_list'),
    path('suppliers/<int:pk>/', SupplierDetailView.as_view(), name='supplier_detail'),

    path('purchase-orders/', PurchaseOrderListCreateView.as_view(), name='po_list'),
    path('purchase-orders/<int:pk>/',
         PurchaseOrderDetailView.as_view(), name='po_detail'),

    path('invoices/', InvoiceListCreateView.as_view(), name='invoice_list'),
    path('invoices/<int:pk>/', InvoiceDetailView.as_view(), name='invoice_detail'),

    path('payments/', PaymentListCreateView.as_view(), name='payment_list'),

    # GRN endpoints
    path('grn/', GoodsReceivedNoteListView.as_view(), name='grn_list'),
    path('grn/<int:pk>/', GoodsReceivedNoteDetailView.as_view(), name='grn_detail'),
    path('grn/create/', create_goods_received_note, name='create_grn'),
    path('grn/<int:pk>/complete/',
         complete_goods_received_note, name='complete_grn'),
]
