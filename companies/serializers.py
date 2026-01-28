# companies/serializers.py
from rest_framework import serializers
from accounts.models import Company, User


class CompanySerializer(serializers.ModelSerializer):
    """Basic company serializer with subscription info"""
    user_count = serializers.ReadOnlyField()
    can_add_users = serializers.ReadOnlyField()
    subscription = serializers.SerializerMethodField()
    billing_email = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = [
            'id', 'name', 'max_sites', 'max_users',
            'user_count', 'can_add_users', 'subscription',
            'billing_email', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_subscription(self, obj):
        """Get company's subscription details"""
        try:
            from billing.models import Subscription
            from billing.serializers import SubscriptionSerializer

            subscription = Subscription.objects.filter(
                company=obj
            ).select_related('plan').first()

            if subscription:
                return SubscriptionSerializer(subscription).data
        except Exception:
            pass
        return None

    def get_billing_email(self, obj):
        """Get billing email from subscription"""
        try:
            from billing.models import Subscription
            subscription = Subscription.objects.filter(company=obj).first()
            return subscription.billing_email if subscription else None
        except Exception:
            return None


class CreateCompanySerializer(serializers.Serializer):
    """Serializer for creating a new company with admin user"""
    # Company info
    company_name = serializers.CharField(max_length=255)
    subscription_plan = serializers.CharField(default='trial')
    billing_email = serializers.EmailField(required=False, allow_blank=True)
    monthly_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, default=0
    )
    max_sites = serializers.IntegerField(default=5, min_value=1)
    max_users = serializers.IntegerField(default=20, min_value=1)

    # Admin user info
    admin_first_name = serializers.CharField(max_length=150)
    admin_last_name = serializers.CharField(max_length=150)
    admin_email = serializers.EmailField()
    admin_phone = serializers.CharField(
        max_length=20, required=False, allow_blank=True)

    # Options
    send_invitation = serializers.BooleanField(default=True)

    def validate_admin_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )
        return value

    def validate_company_name(self, value):
        if Company.objects.filter(name__iexact=value).exists():
            raise serializers.ValidationError(
                "A company with this name already exists."
            )
        return value

    def create(self, validated_data):
        import secrets
        from django.db import transaction

        with transaction.atomic():
            # Create company
            company = Company.objects.create(
                name=validated_data['company_name'],
                max_sites=validated_data.get('max_sites', 5),
                max_users=validated_data.get('max_users', 20),
            )

            # Create admin user
            username = validated_data['admin_email'].split('@')[0]
            temp_password = secrets.token_urlsafe(12)

            user = User.objects.create_user(
                username=username,
                email=validated_data['admin_email'],
                password=temp_password,
                first_name=validated_data['admin_first_name'],
                last_name=validated_data['admin_last_name'],
                phone=validated_data.get('admin_phone', ''),
                company=company,
                role='company_admin'
            )

            # TODO: Send invitation email with credentials

            return {
                'company': company,
                'user': user,
                'temp_password': temp_password
            }
