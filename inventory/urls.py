from django.urls import path
from .views import (
    ItemListCreateView,
    ItemDetailView,
    StockListView,
    StockByLocationView,
    DamageReportListCreateView,
    adjust_stock,
)

urlpatterns = [
    path('items/', ItemListCreateView.as_view(), name='item_list'),
    path('items/<int:pk>/', ItemDetailView.as_view(), name='item_detail'),
    path('stock/', StockListView.as_view(), name='stock_list'),
    path('stock/location/<int:location_id>/',
         StockByLocationView.as_view(), name='stock_by_location'),
    path('stock/adjust/', adjust_stock, name='adjust_stock'),
    path('damage-reports/', DamageReportListCreateView.as_view(),
         name='damage_reports'),
]
