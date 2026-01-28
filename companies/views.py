# companies/views.py - FINAL FIXED VERSION
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.crypto import get_random_string
from accounts.models import Company, User
from accounts.serializers import UserSerializer
from .serializers import (
    CompanySerializer,
    CreateCompanySerializer
)
from .email_utils import send_company_admin_credentials
import logging

logger = logging.getLogger(__name__)


class IsSuperAdmin(IsAuthenticated):
    """Permission: Only super admins"""

    def has_permission(self, request, view):
        return (
            super().has_permission(request, view) and
            hasattr(request.user, 'is_super_admin') and
            request.user.is_super_admin
        )


class SuperAdminCompanyListView(generics.ListAPIView):
    """Super Admin: List all companies"""
    permission_classes = [IsSuperAdmin]
    serializer_class = CompanySerializer
    queryset = Company.objects.all().order_by('-created_at')
    pagination_class = None

    def list(self, request, *args, **kwargs):
        """Return array directly instead of paginated response"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class SuperAdminCreateCompanyView(generics.CreateAPIView):
    """Super Admin: Create new company"""
    permission_classes = [IsSuperAdmin]
    serializer_class = CreateCompanySerializer

    def create(self, request, *args, **kwargs):
        """Enhanced error handling and response structure"""
        serializer = self.get_serializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                'error': 'Validation failed',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            result = serializer.save()

            return Response({
                'message': 'Company created successfully',
                'company': CompanySerializer(result['company']).data,
                'admin_user': UserSerializer(result['user']).data,
                'temporary_password': result['temp_password'],
                'note': 'Please save these credentials and send them to the company admin securely.'
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'error': 'Failed to create company',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SuperAdminCompanyDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Super Admin: Get/Update/Delete company"""
    permission_classes = [IsSuperAdmin]
    serializer_class = CompanySerializer
    queryset = Company.objects.all()

    def update(self, request, *args, **kwargs):
        """Custom update to handle partial updates properly"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(
            instance, data=request.data, partial=partial)

        if not serializer.is_valid():
            return Response({
                'error': 'Validation failed',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        self.perform_update(serializer)

        return Response({
            'message': 'Company updated successfully',
            'company': serializer.data
        })

    def destroy(self, request, *args, **kwargs):
        """Custom delete with confirmation"""
        instance = self.get_object()
        company_name = instance.name

        # Check if company has users
        user_count = User.objects.filter(company=instance).count()
        if user_count > 0:
            return Response({
                'error': f'Cannot delete company with {user_count} active users. Please remove users first.'
            }, status=status.HTTP_400_BAD_REQUEST)

        self.perform_destroy(instance)

        return Response({
            'message': f'Company "{company_name}" deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)


# ✅ NEW: Email Sending View
class SuperAdminSendCredentialsView(generics.GenericAPIView):
    """Super Admin: Send credentials email to company admin"""
    permission_classes = [IsSuperAdmin]
    queryset = Company.objects.all()

    def post(self, request, pk=None):
        """
        Send login credentials email to company admin

        POST /api/companies/{id}/send-credentials/
        """
        try:
            company = self.get_object()

            # ✅ FIXED: Get the admin user for this company using role='company_admin'
            # Based on the error, the field is 'role', not 'is_company_admin'
            admin_user = User.objects.filter(
                company=company,
                role='company_admin'
            ).first()

            # If no company_admin role, try to get the first user of this company
            if not admin_user:
                admin_user = User.objects.filter(company=company).first()

            if not admin_user:
                return Response(
                    {'error': 'No admin user found for this company'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Generate new temporary password using get_random_string
            new_temp_password = get_random_string(12)
            admin_user.set_password(new_temp_password)
            admin_user.save()

            logger.info(
                f"Generated new password for admin: {admin_user.email}")

            # Get subscription info
            subscription_plan = None
            if hasattr(company, 'subscription') and company.subscription:
                try:
                    subscription_plan = company.subscription.plan.display_name
                except Exception as e:
                    logger.warning(
                        f"Could not get subscription plan: {str(e)}")

            # Send email
            admin_name = f"{admin_user.first_name} {admin_user.last_name}"
            email_sent = send_company_admin_credentials(
                company_name=company.name,
                admin_email=admin_user.email,
                admin_name=admin_name,
                temporary_password=new_temp_password,
                subscription_plan=subscription_plan
            )

            if email_sent:
                logger.info(
                    f"✅ Credentials email sent for company {company.name}")
                return Response({
                    'message': 'Credentials email sent successfully',
                    'email_sent': True,
                    'recipient': admin_user.email
                })
            else:
                logger.error(f"❌ Email sending failed for {admin_user.email}")
                return Response(
                    {'error': 'Failed to send email. Please check email configuration.'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        except Company.DoesNotExist:
            return Response(
                {'error': 'Company not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"❌ Error sending credentials email: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return Response(
                {'error': f'Error sending email: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
