# accounts/views.py
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User
from .serializers import (
    UserSerializer,
    CompanyAdminCreateUserSerializer,
    LoginSerializer
)


class IsCompanyAdmin(IsAuthenticated):
    """Permission class for company admin"""

    def has_permission(self, request, view):
        return (
            super().has_permission(request, view) and
            hasattr(request.user, 'can_manage_company_users') and
            request.user.can_manage_company_users
        )


# ============ COMPANY ADMIN USER MANAGEMENT ============

class CompanyAdminCreateUserView(generics.CreateAPIView):
    """Company Admin: Create new user in their company"""
    permission_classes = [IsCompanyAdmin]
    serializer_class = CompanyAdminCreateUserSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['company'] = self.request.user.company
        return context

    def create(self, request, *args, **kwargs):
        """✅ ENHANCED: Better error handling"""
        serializer = self.get_serializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                'error': 'Validation failed',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            result = serializer.save()

            return Response({
                'message': 'User created successfully',
                'user': UserSerializer(result['user']).data,
                'temporary_password': result['temp_password'],
                'note': 'Send these credentials to the user securely'
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'error': 'Failed to create user',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CompanyUserListView(generics.ListAPIView):
    """Company Admin: List all users in their company"""
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer
    pagination_class = None  # ✅ ADDED: Disable pagination

    def get_queryset(self):
        if self.request.user.is_super_admin:
            return User.objects.all().select_related('company').order_by('-created_at')
        return User.objects.filter(
            company=self.request.user.company
        ).select_related('company').order_by('-created_at')

    def list(self, request, *args, **kwargs):
        """✅ ADDED: Return array directly"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class CompanyUserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Company Admin: View/Update/Delete user in their company"""
    permission_classes = [IsCompanyAdmin]
    serializer_class = UserSerializer

    def get_queryset(self):
        return User.objects.filter(company=self.request.user.company)

    def update(self, request, *args, **kwargs):
        """✅ ADDED: Custom update handler"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()

        # ✅ ADDED: Prevent role escalation
        if 'role' in request.data and request.data['role'] == 'super_admin':
            return Response({
                'error': 'Cannot assign super_admin role'
            }, status=status.HTTP_403_FORBIDDEN)

        serializer = self.get_serializer(
            instance, data=request.data, partial=partial)

        if not serializer.is_valid():
            return Response({
                'error': 'Validation failed',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        self.perform_update(serializer)

        return Response({
            'message': 'User updated successfully',
            'user': serializer.data
        })

    def destroy(self, request, *args, **kwargs):
        """✅ ADDED: Prevent self-deletion"""
        instance = self.get_object()

        if instance.id == request.user.id:
            return Response({
                'error': 'Cannot delete your own account'
            }, status=status.HTTP_400_BAD_REQUEST)

        user_email = instance.email
        self.perform_destroy(instance)

        return Response({
            'message': f'User {user_email} deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)


# ============ AUTHENTICATION ============

class LoginView(generics.GenericAPIView):
    """Login for all users"""
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    def post(self, request, *args, **kwargs):
        """✅ ENHANCED: Better error handling and response"""
        serializer = self.get_serializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                'error': 'Invalid credentials',
                'details': serializer.errors
            }, status=status.HTTP_401_UNAUTHORIZED)

        try:
            user = serializer.validated_data['user']
            refresh = RefreshToken.for_user(user)

            # Import here to avoid circular import
            from companies.serializers import CompanySerializer

            return Response({
                'message': 'Login successful',
                'user': UserSerializer(user).data,
                'company': CompanySerializer(user.company).data if user.company else None,
                'tokens': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                }
            })

        except Exception as e:
            return Response({
                'error': 'Login failed',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Get/Update current user profile"""
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        """✅ ADDED: Prevent role/company changes"""
        # Remove role and company from update data
        if 'role' in request.data:
            return Response({
                'error': 'Cannot change your own role'
            }, status=status.HTTP_403_FORBIDDEN)

        if 'company' in request.data:
            return Response({
                'error': 'Cannot change your company'
            }, status=status.HTTP_403_FORBIDDEN)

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
            'message': 'Profile updated successfully',
            'user': serializer.data
        })


class CompanyDetailView(generics.RetrieveAPIView):
    """Get current user's company details"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.is_super_admin:
            return Response(
                {'message': 'Super admin has no company'},
                status=status.HTTP_404_NOT_FOUND
            )

        if not request.user.company:
            return Response(
                {'error': 'No company associated with this user'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Import here to avoid circular import
        from companies.serializers import CompanySerializer
        serializer = CompanySerializer(request.user.company)
        return Response(serializer.data)
