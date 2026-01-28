# billing/views.py
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.db import transaction
from datetime import timedelta

from accounts.models import Company
from .models import (
    SubscriptionPlan,
    Subscription,
    BillingInvoice,
    BillingPayment,
    UsageLog,
    PaymentMethod
)
from .serializers import (
    SubscriptionPlanSerializer,
    SubscriptionSerializer,
    BillingInvoiceSerializer,
    BillingPaymentSerializer,
    UsageLogSerializer,
    PaymentMethodSerializer,
    CreateSubscriptionDTO,
    UpgradeSubscriptionDTO,
    CancelSubscriptionDTO,
    ProcessPaymentDTO
)


# ✅ FIXED: Permission classes
class IsSuperAdmin(IsAuthenticated):
    """Permission: Only super admins"""

    def has_permission(self, request, view):
        return (
            super().has_permission(request, view) and
            hasattr(request.user, 'is_super_admin') and
            request.user.is_super_admin
        )


class IsCompanyAdmin(IsAuthenticated):
    """Permission: Company admin or higher"""

    def has_permission(self, request, view):
        return (
            super().has_permission(request, view) and
            hasattr(request.user, 'is_company_admin') and
            (request.user.is_company_admin or request.user.is_super_admin)
        )


# ============= PUBLIC VIEWS =============

class SubscriptionPlanListView(generics.ListAPIView):
    """List all active subscription plans (public)"""
    permission_classes = [AllowAny]  # ✅ CHANGED: Allow unauthenticated access
    serializer_class = SubscriptionPlanSerializer
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    pagination_class = None  # ✅ ADDED: Disable pagination for this endpoint


# ============= SUPER ADMIN VIEWS =============

class SuperAdminSubscriptionPlanListView(generics.ListCreateAPIView):
    """Super Admin: Manage subscription plans"""
    permission_classes = [IsSuperAdmin]
    serializer_class = SubscriptionPlanSerializer
    queryset = SubscriptionPlan.objects.all()
    pagination_class = None  # ✅ ADDED: Disable pagination


class SuperAdminSubscriptionPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Super Admin: View/Edit/Delete subscription plan"""
    permission_classes = [IsSuperAdmin]
    serializer_class = SubscriptionPlanSerializer
    queryset = SubscriptionPlan.objects.all()


class SuperAdminSubscriptionListView(generics.ListAPIView):
    """Super Admin: View all subscriptions"""
    permission_classes = [IsSuperAdmin]
    serializer_class = SubscriptionSerializer
    queryset = Subscription.objects.all().select_related('company', 'plan')
    pagination_class = None  # ✅ ADDED: Disable pagination


class SuperAdminInvoiceListView(generics.ListAPIView):
    """Super Admin: View all invoices"""
    permission_classes = [IsSuperAdmin]
    serializer_class = BillingInvoiceSerializer
    queryset = BillingInvoice.objects.all().select_related(
        'subscription__company', 'subscription__plan'
    )
    pagination_class = None  # ✅ ADDED: Disable pagination


class SuperAdminPaymentListView(generics.ListAPIView):
    """Super Admin: View all payments"""
    permission_classes = [IsSuperAdmin]
    serializer_class = BillingPaymentSerializer
    queryset = BillingPayment.objects.all().select_related(
        'invoice__subscription__company'
    )
    pagination_class = None  # ✅ ADDED: Disable pagination


@api_view(['POST'])
@permission_classes([IsSuperAdmin])
def create_subscription(request):
    """Super Admin: Create subscription for a company"""
    serializer = CreateSubscriptionDTO(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    print(f"📋 Creating subscription with data: {data}")  # Debug log

    try:
        company = Company.objects.get(id=data['company_id'])
        plan = SubscriptionPlan.objects.get(id=data['plan_id'])
        print(f"✓ Found company: {company.name}, plan: {plan.display_name}")
    except Company.DoesNotExist:
        print(f"❌ Company not found: {data['company_id']}")
        return Response(
            {'error': 'Company not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except SubscriptionPlan.DoesNotExist:
        print(f"❌ Plan not found: {data['plan_id']}")
        return Response(
            {'error': 'Subscription plan not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Check if company already has subscription
    if hasattr(company, 'subscription') and company.subscription is not None:
        print(
            f"⚠️ Company already has subscription: {company.subscription.id}")
        return Response(
            {
                'error': 'Company already has a subscription',
                'subscription_id': company.subscription.id,
                'subscription_status': company.subscription.status
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        with transaction.atomic():
            # Create subscription
            subscription = Subscription.objects.create(
                company=company,
                plan=plan,
                billing_cycle=data['billing_cycle'],
                billing_email=data['billing_email'],
                status='trial' if data.get(
                    'start_with_trial', True) else 'active',
                current_period_start=timezone.now(),
            )
            print(f"✓ Created subscription: {subscription.id}")

            # Create first invoice if not trial
            if not data.get('start_with_trial', True):
                invoice = BillingInvoice.objects.create(
                    subscription=subscription,
                    subtotal=subscription.current_price,
                    invoice_date=timezone.now().date(),
                    due_date=timezone.now().date() + timedelta(days=7),
                    period_start=subscription.current_period_start.date(),
                    period_end=subscription.current_period_end.date(),
                    status='open'
                )
                print(f"✓ Created invoice: {invoice.invoice_number}")

        print(f"🎉 Subscription created successfully")
        return Response(
            SubscriptionSerializer(subscription).data,
            status=status.HTTP_201_CREATED
        )

    except Exception as e:
        print(f"❌ Error creating subscription: {str(e)}")
        import traceback
        traceback.print_exc()
        return Response(
            {'error': f'Failed to create subscription: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

# ============= COMPANY ADMIN VIEWS =============


class CompanySubscriptionView(generics.RetrieveAPIView):
    """Company Admin: View own subscription"""
    permission_classes = [IsAuthenticated]
    serializer_class = SubscriptionSerializer

    def get_object(self):
        if self.request.user.is_super_admin:
            # ✅ FIXED: Return proper error response
            from rest_framework.exceptions import NotFound
            raise NotFound('Super admin has no subscription')

        if not hasattr(self.request.user.company, 'subscription'):
            from rest_framework.exceptions import NotFound
            raise NotFound('No subscription found for this company')

        return self.request.user.company.subscription


class CompanyInvoiceListView(generics.ListAPIView):
    """Company Admin: View own invoices"""
    permission_classes = [IsAuthenticated]
    serializer_class = BillingInvoiceSerializer
    pagination_class = None  # ✅ ADDED: Disable pagination

    def get_queryset(self):
        if self.request.user.is_super_admin:
            return BillingInvoice.objects.none()

        return BillingInvoice.objects.filter(
            subscription__company=self.request.user.company
        ).select_related('subscription__plan').order_by('-invoice_date')


class CompanyInvoiceDetailView(generics.RetrieveAPIView):
    """Company Admin: View invoice details"""
    permission_classes = [IsAuthenticated]
    serializer_class = BillingInvoiceSerializer

    def get_queryset(self):
        if self.request.user.is_super_admin:
            return BillingInvoice.objects.none()

        return BillingInvoice.objects.filter(
            subscription__company=self.request.user.company
        )


class CompanyPaymentListView(generics.ListAPIView):
    """Company Admin: View own payments"""
    permission_classes = [IsAuthenticated]
    serializer_class = BillingPaymentSerializer
    pagination_class = None  # ✅ ADDED: Disable pagination

    def get_queryset(self):
        if self.request.user.is_super_admin:
            return BillingPayment.objects.none()

        return BillingPayment.objects.filter(
            invoice__subscription__company=self.request.user.company
        ).select_related('invoice').order_by('-payment_date')


class CompanyUsageLogListView(generics.ListAPIView):
    """Company Admin: View usage logs"""
    permission_classes = [IsAuthenticated]
    serializer_class = UsageLogSerializer
    pagination_class = None  # ✅ ADDED: Disable pagination

    def get_queryset(self):
        if self.request.user.is_super_admin:
            return UsageLog.objects.none()

        return UsageLog.objects.filter(
            company=self.request.user.company
        ).order_by('-recorded_at')


class CompanyPaymentMethodListView(generics.ListCreateAPIView):
    """Company Admin: Manage payment methods"""
    permission_classes = [IsCompanyAdmin]
    serializer_class = PaymentMethodSerializer
    pagination_class = None  # ✅ ADDED: Disable pagination

    def get_queryset(self):
        return PaymentMethod.objects.filter(
            company=self.request.user.company
        )

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company)


class CompanyPaymentMethodDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Company Admin: View/Edit/Delete payment method"""
    permission_classes = [IsCompanyAdmin]
    serializer_class = PaymentMethodSerializer

    def get_queryset(self):
        return PaymentMethod.objects.filter(
            company=self.request.user.company
        )


@api_view(['POST'])
@permission_classes([IsCompanyAdmin])
def upgrade_subscription(request):
    """Company Admin: Upgrade/downgrade subscription"""
    serializer = UpgradeSubscriptionDTO(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        subscription = request.user.company.subscription
        new_plan = SubscriptionPlan.objects.get(id=data['new_plan_id'])
    except Subscription.DoesNotExist:
        return Response(
            {'error': 'No active subscription found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except SubscriptionPlan.DoesNotExist:
        return Response(
            {'error': 'Plan not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    with transaction.atomic():
        old_plan = subscription.plan
        subscription.plan = new_plan

        if 'billing_cycle' in data:
            subscription.billing_cycle = data['billing_cycle']

        if data.get('apply_immediately', True):
            # Pro-rate and create new invoice
            days_remaining = subscription.days_until_renewal
            old_daily_rate = float(subscription.current_price) / 30
            refund = old_daily_rate * days_remaining

            new_amount = float(subscription.current_price) - refund

            if new_amount > 0:
                BillingInvoice.objects.create(
                    subscription=subscription,
                    subtotal=new_amount,
                    invoice_date=timezone.now().date(),
                    due_date=timezone.now().date() + timedelta(days=7),
                    period_start=timezone.now().date(),
                    period_end=subscription.current_period_end.date(),
                    status='open',
                    notes=f'Upgrade from {old_plan.display_name} to {new_plan.display_name}'
                )

        subscription.save()

    return Response(
        SubscriptionSerializer(subscription).data,
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@permission_classes([IsCompanyAdmin])
def cancel_subscription(request):
    """Company Admin: Cancel subscription"""
    serializer = CancelSubscriptionDTO(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        subscription = request.user.company.subscription
    except Subscription.DoesNotExist:
        return Response(
            {'error': 'No active subscription found'},
            status=status.HTTP_404_NOT_FOUND
        )

    subscription.cancel(reason=data.get('reason', ''))

    if not data.get('cancel_immediately', False):
        # Allow access until end of period
        subscription.status = 'active'
        subscription.auto_renew = False
        subscription.save()

    return Response(
        {
            'message': 'Subscription cancelled successfully',
            'subscription': SubscriptionSerializer(subscription).data
        },
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@permission_classes([IsSuperAdmin])
def process_payment(request):
    """Super Admin: Record a payment"""
    serializer = ProcessPaymentDTO(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        invoice = BillingInvoice.objects.get(id=data['invoice_id'])
    except BillingInvoice.DoesNotExist:
        return Response(
            {'error': 'Invoice not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    with transaction.atomic():
        payment = BillingPayment.objects.create(
            invoice=invoice,
            amount=data['amount'],
            payment_method=data['payment_method'],
            payment_status='completed',
            transaction_id=data.get('transaction_id', ''),
            mpesa_receipt_number=data.get('mpesa_receipt_number', ''),
            phone_number=data.get('phone_number', ''),
            payment_date=timezone.now(),
            processed_by=request.user,
            notes=data.get('notes', '')
        )

    return Response(
        BillingPaymentSerializer(payment).data,
        status=status.HTTP_201_CREATED
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def billing_dashboard(request):
    """Get billing dashboard summary"""
    if request.user.is_super_admin:
        # Super admin sees platform-wide stats
        total_subscriptions = Subscription.objects.count()
        active_subscriptions = Subscription.objects.filter(
            status='active').count()
        trial_subscriptions = Subscription.objects.filter(
            status='trial').count()

        # Calculate MRR (Monthly Recurring Revenue)
        mrr = sum([
            float(sub.plan.monthly_price)
            for sub in Subscription.objects.filter(
                status__in=['active', 'trial'],
                billing_cycle='monthly'
            )
        ])

        # Add yearly subscriptions (divided by 12)
        mrr += sum([
            float(sub.plan.yearly_price or 0) / 12
            for sub in Subscription.objects.filter(
                status__in=['active', 'trial'],
                billing_cycle='yearly'
            )
        ])

        # Unpaid invoices
        unpaid_amount = sum([
            float(inv.balance_due)
            for inv in BillingInvoice.objects.filter(status='open')
        ])

        return Response({
            'total_subscriptions': total_subscriptions,
            'active_subscriptions': active_subscriptions,
            'trial_subscriptions': trial_subscriptions,
            'monthly_recurring_revenue': round(mrr, 2),
            'unpaid_amount': round(unpaid_amount, 2),
        })
    else:
        # Company admin sees their own billing info
        try:
            subscription = request.user.company.subscription

            unpaid_invoices = BillingInvoice.objects.filter(
                subscription=subscription,
                status='open'
            )

            return Response({
                'subscription': SubscriptionSerializer(subscription).data,
                'unpaid_invoices_count': unpaid_invoices.count(),
                'unpaid_amount': sum([
                    float(inv.balance_due) for inv in unpaid_invoices
                ]),
                'next_billing_date': subscription.current_period_end,
                'next_billing_amount': float(subscription.current_price),
            })
        except Subscription.DoesNotExist:
            return Response(
                {'error': 'No subscription found'},
                status=status.HTTP_404_NOT_FOUND
            )
