from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import Company, User


class CompanySerializer(serializers.ModelSerializer):
    days_until_expiry = serializers.ReadOnlyField()
    is_trial_active = serializers.ReadOnlyField()

    class Meta:
        model = Company
        fields = [
            'id', 'name', 'subscription_plan', 'subscription_status',
            'trial_ends_at', 'max_sites', 'max_users',
            'days_until_expiry', 'is_trial_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class UserSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    can_approve_requests = serializers.ReadOnlyField()
    can_dispatch = serializers.ReadOnlyField()
    can_request_items = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'company', 'company_name',
            'can_approve_requests', 'can_dispatch', 'can_request_items',
            'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
        extra_kwargs = {
            'password': {'write_only': True}
        }


class RegisterSerializer(serializers.Serializer):
    # Company info
    company_name = serializers.CharField(max_length=255)

    # User info
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    phone = serializers.CharField(
        max_length=20, required=False, allow_blank=True)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "This email is already registered.")
        return value

    def create(self, validated_data):
        # Create company
        company = Company.objects.create(
            name=validated_data['company_name']
        )

        # Create user (as operations_manager by default)
        username = validated_data['email'].split('@')[0]
        user = User.objects.create_user(
            username=username,
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            phone=validated_data.get('phone', ''),
            company=company,
            role='operations_manager'  # First user is always ops manager
        )

        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            raise serializers.ValidationError(
                "Email and password are required.")

        # Get user by email
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid credentials.")

        # Check password directly
        if not user.check_password(password):
            raise serializers.ValidationError("Invalid credentials.")

        if not user.is_active:
            raise serializers.ValidationError("Account is disabled.")

        data['user'] = user
        return data
