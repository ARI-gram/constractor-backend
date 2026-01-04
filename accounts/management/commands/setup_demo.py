# accounts/management/commands/setup_demo.py
"""
Management command to set up demo data for testing
Usage: python manage.py setup_demo
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import Company, User
from sites.models import Location
from inventory.models import Item, Stock
from datetime import timedelta


class Command(BaseCommand):
    help = 'Sets up demo company with sample data'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('Setting up demo data...'))

        # Create demo company
        company, created = Company.objects.get_or_create(
            name="ABC Construction Ltd",
            defaults={
                'subscription_plan': 'trial',
                'subscription_status': 'active',
                'trial_ends_at': timezone.now() + timedelta(days=14),
                'max_sites': 5,
                'max_users': 20,
            }
        )

        if created:
            self.stdout.write(self.style.SUCCESS(
                f'✓ Created company: {company.name}'))
        else:
            self.stdout.write(self.style.WARNING(
                f'Company already exists: {company.name}'))

        # Create users
        users_data = [
            {
                'username': 'john.manager',
                'email': 'john@abc.com',
                'first_name': 'John',
                'last_name': 'Manager',
                'role': 'operations_manager',
                'password': 'demo1234',
            },
            {
                'username': 'sarah.warehouse',
                'email': 'sarah@abc.com',
                'first_name': 'Sarah',
                'last_name': 'Williams',
                'role': 'warehouse_manager',
                'password': 'demo1234',
            },
            {
                'username': 'mike.keeper',
                'email': 'mike@abc.com',
                'first_name': 'Mike',
                'last_name': 'Johnson',
                'role': 'warehouse_keeper',
                'password': 'demo1234',
            },
            {
                'username': 'jane.foreman',
                'email': 'jane@abc.com',
                'first_name': 'Jane',
                'last_name': 'Smith',
                'role': 'site_foreman',
                'password': 'demo1234',
            },
            {
                'username': 'tom.driver',
                'email': 'tom@abc.com',
                'first_name': 'Tom',
                'last_name': 'Brown',
                'role': 'driver',
                'password': 'demo1234',
            },
        ]

        for user_data in users_data:
            password = user_data.pop('password')
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults={**user_data, 'company': company}
            )
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(self.style.SUCCESS(
                    f'✓ Created user: {user.username} ({user.role})'))

        # Create locations
        locations_data = [
            {
                'name': 'Main Warehouse',
                'location_type': 'warehouse',
                'address': 'Industrial Area, Nairobi',
                'contact_person': 'Sarah Williams',
                'contact_phone': '+254712345678',
            },
            {
                'name': 'Site Alpha - Westlands Tower',
                'location_type': 'site',
                'address': 'Westlands, Nairobi',
                'contact_person': 'Jane Smith',
                'contact_phone': '+254723456789',
            },
            {
                'name': 'Site Beta - Kilimani Apartments',
                'location_type': 'site',
                'address': 'Kilimani, Nairobi',
                'contact_person': 'James Ochieng',
                'contact_phone': '+254734567890',
            },
        ]

        for loc_data in locations_data:
            location, created = Location.objects.get_or_create(
                company=company,
                name=loc_data['name'],
                defaults=loc_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(
                    f'✓ Created location: {location.name}'))

        # Create sample items
        items_data = [
            {
                'name': 'Cement (50kg bags)',
                'item_code': 'CEM-001',
                'item_type': 'consumable',
                'unit': 'bags',
                'unit_price': 850.00,
            },
            {
                'name': 'Steel Bars (12mm)',
                'item_code': 'STL-012',
                'item_type': 'consumable',
                'unit': 'pcs',
                'unit_price': 1200.00,
            },
            {
                'name': 'Power Drill Heavy Duty',
                'item_code': 'DRL-HD500',
                'item_type': 'returnable',
                'unit': 'pcs',
                'unit_price': 15000.00,
                'requires_condition_check': True,
            },
            {
                'name': 'Scaffolding Set',
                'item_code': 'SCF-SET-A',
                'item_type': 'returnable',
                'unit': 'set',
                'unit_price': 45000.00,
                'requires_condition_check': True,
            },
            {
                'name': 'Safety Helmets',
                'item_code': 'SAF-HEL-001',
                'item_type': 'returnable',
                'unit': 'pcs',
                'unit_price': 800.00,
            },
        ]

        warehouse = Location.objects.get(
            company=company, name='Main Warehouse')

        for item_data in items_data:
            item, created = Item.objects.get_or_create(
                company=company,
                item_code=item_data['item_code'],
                defaults=item_data
            )
            if created:
                # Add initial stock to warehouse
                Stock.objects.create(
                    item=item,
                    location=warehouse,
                    quantity=100 if item.item_type == 'consumable' else 20,
                    condition='good'
                )
                self.stdout.write(self.style.SUCCESS(
                    f'✓ Created item: {item.name}'))

        self.stdout.write(self.style.SUCCESS('\n🎉 Demo data setup complete!'))
        self.stdout.write(self.style.WARNING('\nDemo Login Credentials:'))
        self.stdout.write(
            '  Username: john.manager | Password: demo1234 | Role: Operations Manager')
        self.stdout.write(
            '  Username: sarah.warehouse | Password: demo1234 | Role: Warehouse Manager')
        self.stdout.write(
            '  Username: jane.foreman | Password: demo1234 | Role: Site Foreman')
        self.stdout.write(
            '  Username: tom.driver | Password: demo1234 | Role: Driver')
