from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from promotions.models import PromotionCategory, PromoCode


class Command(BaseCommand):
    help = 'Create sample promo codes for testing'

    def handle(self, *args, **options):
        # Create sample categories
        categories_data = [
            {
                'name': 'Welcome Offer',
                'description': 'Welcome offers for new users',
                'color': '#10B981',
                'icon': '🎉'
            },
            {
                'name': 'Seasonal Sale',
                'description': 'Seasonal discounts and offers',
                'color': '#F59E0B',
                'icon': '🍂'
            },
            {
                'name': 'Loyalty Reward',
                'description': 'Rewards for loyal customers',
                'color': '#8B5CF6',
                'icon': '⭐'
            },
            {
                'name': 'Flash Sale',
                'description': 'Limited time flash sales',
                'color': '#EF4444',
                'icon': '⚡'
            }
        ]

        categories = []
        for cat_data in categories_data:
            category, created = PromotionCategory.objects.get_or_create(
                name=cat_data['name'],
                defaults=cat_data
            )
            categories.append(category)
            if created:
                self.stdout.write(f'Created category: {category.name}')

        # Get or create admin user
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()

        # Create sample promo codes
        now = timezone.now()
        promo_codes_data = [
            {
                'code': 'WELCOME20',
                'title': 'Welcome 20% Off',
                'description': 'Get 20% off on your first booking',
                'category': categories[0],
                'discount_type': 'percentage',
                'discount_value': 20.00,
                'max_discount': 500.00,
                'max_uses': 100,
                'max_uses_per_user': 1,
                'min_booking_amount': 100.00,
                'start_date': now,
                'end_date': now + timedelta(days=30),
                'is_active': True,
                'status': 'active'
            },
            {
                'code': 'SAVE100',
                'title': 'Save Rs.100',
                'description': 'Get Rs.100 off on bookings above Rs.500',
                'category': categories[1],
                'discount_type': 'fixed',
                'discount_value': 100.00,
                'max_discount': None,
                'max_uses': 50,
                'max_uses_per_user': 2,
                'min_booking_amount': 500.00,
                'start_date': now,
                'end_date': now + timedelta(days=15),
                'is_active': True,
                'status': 'active'
            },
            {
                'code': 'LOYALTY15',
                'title': 'Loyalty 15% Off',
                'description': '15% off for our loyal customers',
                'category': categories[2],
                'discount_type': 'percentage',
                'discount_value': 15.00,
                'max_discount': 300.00,
                'max_uses': 200,
                'max_uses_per_user': 3,
                'min_booking_amount': 200.00,
                'start_date': now,
                'end_date': now + timedelta(days=60),
                'is_active': True,
                'status': 'active'
            },
            {
                'code': 'FLASH50',
                'title': 'Flash Sale 50% Off',
                'description': 'Limited time 50% off on all bookings',
                'category': categories[3],
                'discount_type': 'percentage',
                'discount_value': 50.00,
                'max_discount': 1000.00,
                'max_uses': 25,
                'max_uses_per_user': 1,
                'min_booking_amount': 100.00,
                'start_date': now,
                'end_date': now + timedelta(days=3),
                'is_active': True,
                'status': 'active'
            },
            {
                'code': 'FIRSTBOOK',
                'title': 'First Booking Free',
                'description': 'Get your first booking absolutely free',
                'category': categories[0],
                'discount_type': 'fixed',
                'discount_value': 200.00,
                'max_discount': None,
                'max_uses': 20,
                'max_uses_per_user': 1,
                'min_booking_amount': 200.00,
                'start_date': now,
                'end_date': now + timedelta(days=7),
                'is_active': True,
                'status': 'active'
            },
            {
                'code': 'WEEKEND25',
                'title': 'Weekend Special 25% Off',
                'description': '25% off on weekend bookings',
                'category': categories[1],
                'discount_type': 'percentage',
                'discount_value': 25.00,
                'max_discount': 400.00,
                'max_uses': 75,
                'max_uses_per_user': 2,
                'min_booking_amount': 150.00,
                'start_date': now,
                'end_date': now + timedelta(days=45),
                'is_active': True,
                'status': 'active'
            }
        ]

        created_count = 0
        for promo_data in promo_codes_data:
            promo_code, created = PromoCode.objects.get_or_create(
                code=promo_data['code'],
                defaults={
                    **promo_data,
                    'created_by': admin_user
                }
            )
            if created:
                created_count += 1
                self.stdout.write(f'Created promo code: {promo_code.code} - {promo_code.title}')

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {created_count} promo codes and {len(categories)} categories!'
            )
        )
        
        # Display created codes
        self.stdout.write('\nCreated Promo Codes:')
        for code in PromoCode.objects.all():
            self.stdout.write(f'  - {code.code}: {code.title} ({code.discount_type})')
