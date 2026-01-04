from django.urls import path
from .views import (
    MovementListView, MovementDetailView,
    request_movement, approve_movement, reject_movement,
    dispatch_movement, receive_movement, MovementLogListView
)

urlpatterns = [
    path('', MovementListView.as_view(), name='movement_list'),
    path('<int:pk>/', MovementDetailView.as_view(), name='movement_detail'),
    path('request/', request_movement, name='request_movement'),
    path('<int:pk>/approve/', approve_movement, name='approve_movement'),
    path('<int:pk>/reject/', reject_movement, name='reject_movement'),
    path('<int:pk>/dispatch/', dispatch_movement, name='dispatch_movement'),
    path('<int:pk>/receive/', receive_movement, name='receive_movement'),
    path('<int:movement_id>/logs/',
         MovementLogListView.as_view(), name='movement_logs'),
]
