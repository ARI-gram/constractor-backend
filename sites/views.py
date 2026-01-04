from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from .models import Location
from .serializers import LocationSerializer


class LocationListCreateView(generics.ListCreateAPIView):
    """List all locations or create new location"""
    permission_classes = [IsAuthenticated]
    serializer_class = LocationSerializer
    filter_backends = [filters.SearchFilter,
                       filters.OrderingFilter, DjangoFilterBackend]
    search_fields = ['name', 'address', 'contact_person']
    ordering_fields = ['name', 'created_at', 'location_type']
    filterset_fields = ['location_type', 'status', 'is_active']

    def get_queryset(self):
        return Location.objects.filter(company=self.request.user.company)

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company)


class LocationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Get, update or delete specific location"""
    permission_classes = [IsAuthenticated]
    serializer_class = LocationSerializer

    def get_queryset(self):
        return Location.objects.filter(company=self.request.user.company)
