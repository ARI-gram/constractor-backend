# constractor-backend/accounts/urls.py
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    # Company User Management
    CompanyAdminCreateUserView,
    CompanyUserListView,
    CompanyUserDetailView,

    # Authentication
    LoginView,
    UserProfileView,
    CompanyDetailView,
)

urlpatterns = [
    # Authentication
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', UserProfileView.as_view(), name='user_profile'),
    path('company/', CompanyDetailView.as_view(), name='company_detail'),

    # Company User Management
    path('company/users/', CompanyUserListView.as_view(), name='company_user_list'),
    path('company/users/create/', CompanyAdminCreateUserView.as_view(),
         name='company_create_user'),
    path('company/users/<int:pk>/', CompanyUserDetailView.as_view(),
         name='company_user_detail'),
]
