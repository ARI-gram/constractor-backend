# companies/urls.py - WITH EMAIL ENDPOINT
from django.urls import path
from .views import (
    SuperAdminCompanyListView,
    SuperAdminCreateCompanyView,
    SuperAdminCompanyDetailView,
    SuperAdminSendCredentialsView,
)

app_name = 'companies'

urlpatterns = [
    path('', SuperAdminCompanyListView.as_view(), name='list'),
    path('create/', SuperAdminCreateCompanyView.as_view(), name='create'),
    path('<int:pk>/', SuperAdminCompanyDetailView.as_view(), name='detail'),
    path('<int:pk>/send-credentials/', SuperAdminSendCredentialsView.as_view(),
         name='send-credentials'),
]
