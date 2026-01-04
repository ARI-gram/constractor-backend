from django.urls import path
from .views import LocationListCreateView, LocationDetailView

urlpatterns = [
    path('locations/', LocationListCreateView.as_view(), name='location_list'),
    path('locations/<int:pk>/', LocationDetailView.as_view(), name='location_detail'),
]
