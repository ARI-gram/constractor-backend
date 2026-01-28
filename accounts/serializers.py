# accounts/serializers.py
from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, Company
import secrets


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    company_name = serializers.CharField(source='company.name', read_only=True)

    # ✅ ADDED: Computed properties from model
    is_super_admin = serializers.ReadOnlyField()
    is_company_admin = serializers.ReadOnlyField()
    can_manage_company_users = serializers.ReadOnlyField()
    can_approve_requests = serializers.ReadOnlyField()
    can_dispatch = serializers.ReadOnlyField()
    can_request_items = serializers.ReadOnlyField()
    can_receive_goods = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'company', 'company_name',
            'is_super_admin', 'is_company_admin',
            'can_manage_company_users', 'can_approve_requests',
            'can_dispatch', 'can_request_items', 'can_receive_goods',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'username', 'created_at', 'updated_at']
        extra_kwargs = {
            'password': {'write_only': True}
        }


class CompanyAdminCreateUserSerializer(serializers.Serializer):
    """Serializer for company admin creating new users"""
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    phone = serializers.CharField(
        max_length=20, required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=User.ROLE_CHOICES)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )
        return value

    def validate_role(self, value):
        if value == 'super_admin':
            raise serializers.ValidationError(
                "Cannot create super admin users through this endpoint."
            )
        return value

    def create(self, validated_data):
        from django.db import transaction

        # Get company from context
        company = self.context.get('company')
        if not company:
            raise serializers.ValidationError("Company not found in context")

        with transaction.atomic():
            # Generate username from email
            username = validated_data['email'].split('@')[0]

            # Ensure username is unique
            base_username = username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{counter}"
                counter += 1

            # Generate temporary password
            temp_password = secrets.token_urlsafe(12)

            # Create user
            user = User.objects.create_user(
                username=username,
                email=validated_data['email'],
                password=temp_password,
                first_name=validated_data['first_name'],
                last_name=validated_data['last_name'],
                phone=validated_data.get('phone', ''),
                company=company,
                role=validated_data['role']
            )

            # TODO: Send invitation email with credentials

            return {
                'user': user,
                'temp_password': temp_password
            }


class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            raise serializers.ValidationError(
                "Must include 'email' and 'password'."
            )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid credentials.")

        # Authenticate using username (since Django's default uses username)
        authenticated_user = authenticate(
            username=user.username,
            password=password
        )

        if not authenticated_user:
            raise serializers.ValidationError("Invalid credentials.")

        if not authenticated_user.is_active:
            raise serializers.ValidationError("User account is disabled.")

        data['user'] = authenticated_user
        return data
