# billing/urls.py
from django.urls import path
from .views import (
    # Public
    SubscriptionPlanListView,

    # Super Admin - Plans
    SuperAdminSubscriptionPlanListView,
    SuperAdminSubscriptionPlanDetailView,

    # Super Admin - Subscriptions
    SuperAdminSubscriptionListView,
    create_subscription,

    # Super Admin - Invoices & Payments
    SuperAdminInvoiceListView,
    SuperAdminPaymentListView,
    process_payment,

    # Company Admin - Subscription
    CompanySubscriptionView,
    upgrade_subscription,
    cancel_subscription,

    # Company Admin - Invoices & Payments
    CompanyInvoiceListView,
    CompanyInvoiceDetailView,
    CompanyPaymentListView,

    # Company Admin - Usage & Payment Methods
    CompanyUsageLogListView,
    CompanyPaymentMethodListView,
    CompanyPaymentMethodDetailView,

    # Dashboard
    billing_dashboard,
)

urlpatterns = [
    # ===== PUBLIC =====
    path('plans/', SubscriptionPlanListView.as_view(), name='subscription_plans'),

    # ===== SUPER ADMIN =====
    # Plans
    path('admin/plans/', SuperAdminSubscriptionPlanListView.as_view(),
         name='admin_plans'),
    path('admin/plans/<int:pk>/', SuperAdminSubscriptionPlanDetailView.as_view(),
         name='admin_plan_detail'),

    # Subscriptions
    path('admin/subscriptions/', SuperAdminSubscriptionListView.as_view(),
         name='admin_subscriptions'),
    path('admin/subscriptions/create/', create_subscription,
         name='admin_create_subscription'),

    # Invoices & Payments
    path('admin/invoices/', SuperAdminInvoiceListView.as_view(),
         name='admin_invoices'),
    path('admin/payments/', SuperAdminPaymentListView.as_view(),
         name='admin_payments'),
    path('admin/payments/process/', process_payment,
         name='admin_process_payment'),

    # ===== COMPANY ADMIN =====
    # Subscription
    path('subscription/', CompanySubscriptionView.as_view(),
         name='company_subscription'),
    path('subscription/upgrade/', upgrade_subscription,
         name='upgrade_subscription'),
    path('subscription/cancel/', cancel_subscription,
         name='cancel_subscription'),

    # Invoices
    path('invoices/', CompanyInvoiceListView.as_view(),
         name='company_invoices'),
    path('invoices/<int:pk>/', CompanyInvoiceDetailView.as_view(),
         name='company_invoice_detail'),

    # Payments
    path('payments/', CompanyPaymentListView.as_view(),
         name='company_payments'),

    # Usage & Payment Methods
    path('usage/', CompanyUsageLogListView.as_view(),
         name='company_usage'),
    path('payment-methods/', CompanyPaymentMethodListView.as_view(),
         name='company_payment_methods'),
    path('payment-methods/<int:pk>/', CompanyPaymentMethodDetailView.as_view(),
         name='company_payment_method_detail'),

    # Dashboard
    path('dashboard/', billing_dashboard, name='billing_dashboard'),
]
