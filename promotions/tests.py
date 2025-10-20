from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from .models import PromotionCategory, PromoCode, PromoCodeUsage
from .services import PromoCodeService
from booking.models import Turf, Booking


class PromoCodeModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = PromotionCategory.objects.create(
            name='Test Category',
            description='Test category description',
            color='#FF0000',
            icon='🎯'
        )
        
        self.turf = Turf.objects.create(
            name='Test Turf',
            location='Test Location',
            owner=self.user
        )
        
        self.promo_code = PromoCode.objects.create(
            code='TEST20',
            title='Test 20% Off',
            description='Test promo code',
            category=self.category,
            discount_type='percentage',
            discount_value=Decimal('20.00'),
            max_discount=Decimal('100.00'),
            max_uses=10,
            max_uses_per_user=2,
            min_booking_amount=Decimal('100.00'),
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=30),
            created_by=self.user
        )

    def test_promo_code_creation(self):
        """Test promo code creation"""
        self.assertEqual(self.promo_code.code, 'TEST20')
        self.assertEqual(self.promo_code.discount_type, 'percentage')
        self.assertEqual(self.promo_code.discount_value, Decimal('20.00'))
        self.assertTrue(self.promo_code.is_valid)

    def test_promo_code_calculate_discount_percentage(self):
        """Test percentage discount calculation"""
        booking_amount = Decimal('500.00')
        expected_discount = Decimal('100.00')  # 20% of 500, capped at max_discount
        actual_discount = self.promo_code.calculate_discount(booking_amount)
        self.assertEqual(actual_discount, expected_discount)

    def test_promo_code_calculate_discount_fixed(self):
        """Test fixed amount discount calculation"""
        fixed_promo = PromoCode.objects.create(
            code='FIXED50',
            title='Fixed Rs.50 Off',
            category=self.category,
            discount_type='fixed',
            discount_value=Decimal('50.00'),
            min_booking_amount=Decimal('100.00'),
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=30),
            created_by=self.user
        )
        
        booking_amount = Decimal('200.00')
        expected_discount = Decimal('50.00')
        actual_discount = fixed_promo.calculate_discount(booking_amount)
        self.assertEqual(actual_discount, expected_discount)

    def test_promo_code_minimum_amount_validation(self):
        """Test minimum booking amount validation"""
        booking_amount = Decimal('50.00')  # Less than min_booking_amount
        discount = self.promo_code.calculate_discount(booking_amount)
        self.assertEqual(discount, Decimal('0.00'))

    def test_promo_code_expired(self):
        """Test expired promo code"""
        expired_promo = PromoCode.objects.create(
            code='EXPIRED',
            title='Expired Code',
            category=self.category,
            discount_type='percentage',
            discount_value=Decimal('10.00'),
            start_date=timezone.now() - timedelta(days=10),
            end_date=timezone.now() - timedelta(days=1),
            created_by=self.user
        )
        
        self.assertTrue(expired_promo.is_expired)
        self.assertFalse(expired_promo.is_valid)


class PromoCodeServiceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = PromotionCategory.objects.create(
            name='Test Category',
            color='#FF0000',
            icon='🎯'
        )
        
        self.turf = Turf.objects.create(
            name='Test Turf',
            location='Test Location',
            owner=self.user
        )
        
        self.promo_code = PromoCode.objects.create(
            code='SERVICE20',
            title='Service Test 20% Off',
            category=self.category,
            discount_type='percentage',
            discount_value=Decimal('20.00'),
            max_discount=Decimal('100.00'),
            max_uses=5,
            max_uses_per_user=1,
            min_booking_amount=Decimal('100.00'),
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=30),
            created_by=self.user
        )
        
        self.service = PromoCodeService()

    def test_validate_promo_code_success(self):
        """Test successful promo code validation"""
        result = self.service.validate_promo_code(
            'SERVICE20', 
            self.user, 
            Decimal('200.00'), 
            self.turf.id
        )
        
        self.assertTrue(result['valid'])
        self.assertEqual(result['discount_amount'], 40.0)  # 20% of 200
        self.assertEqual(result['final_amount'], 160.0)

    def test_validate_promo_code_invalid_code(self):
        """Test validation with invalid promo code"""
        result = self.service.validate_promo_code(
            'INVALID', 
            self.user, 
            Decimal('200.00'), 
            self.turf.id
        )
        
        self.assertFalse(result['valid'])
        self.assertIn('Invalid promo code', result['error'])

    def test_validate_promo_code_insufficient_amount(self):
        """Test validation with insufficient booking amount"""
        result = self.service.validate_promo_code(
            'SERVICE20', 
            self.user, 
            Decimal('50.00'), 
            self.turf.id
        )
        
        self.assertFalse(result['valid'])
        self.assertIn('Minimum booking amount', result['error'])

    def test_validate_promo_code_max_uses_reached(self):
        """Test validation when max uses reached"""
        # Create usage records to reach max uses
        for i in range(5):
            PromoCodeUsage.objects.create(
                promo_code=self.promo_code,
                user=self.user,
                booking=None,  # We'll handle this in real implementation
                discount_amount=Decimal('20.00'),
                original_amount=Decimal('100.00'),
                final_amount=Decimal('80.00')
            )
        
        result = self.service.validate_promo_code(
            'SERVICE20', 
            self.user, 
            Decimal('200.00'), 
            self.turf.id
        )
        
        self.assertFalse(result['valid'])
        self.assertIn('usage limit', result['error'])

    def test_apply_promo_code_success(self):
        """Test successful promo code application"""
        # Create a booking
        booking = Booking.objects.create(
            user=self.user,
            turf=self.turf,
            total_amount=Decimal('200.00'),
            status='pending'
        )
        
        result = self.service.apply_promo_code(
            'SERVICE20',
            self.user,
            booking,
            Decimal('200.00')
        )
        
        self.assertTrue(result['success'])
        self.assertEqual(result['discount_amount'], 40.0)
        self.assertEqual(result['final_amount'], 160.0)
        
        # Check usage record was created
        usage = PromoCodeUsage.objects.get(promo_code=self.promo_code, user=self.user)
        self.assertEqual(usage.discount_amount, Decimal('40.00'))


class PromoCodeAPITest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = PromotionCategory.objects.create(
            name='API Test Category',
            color='#00FF00',
            icon='🚀'
        )
        
        self.turf = Turf.objects.create(
            name='API Test Turf',
            location='API Test Location',
            owner=self.user
        )
        
        self.promo_code = PromoCode.objects.create(
            code='API20',
            title='API Test 20% Off',
            category=self.category,
            discount_type='percentage',
            discount_value=Decimal('20.00'),
            max_discount=Decimal('100.00'),
            max_uses=10,
            max_uses_per_user=2,
            min_booking_amount=Decimal('100.00'),
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=30),
            created_by=self.user
        )

    def test_validate_promo_code_api_success(self):
        """Test successful promo code validation via API"""
        self.client.force_login(self.user)
        
        data = {
            'promo_code': 'API20',
            'booking_amount': 200.0,
            'turf_id': self.turf.id
        }
        
        response = self.client.post(
            '/promotions/api/validate-promo-code/',
            data=data,
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertTrue(result['valid'])
        self.assertEqual(result['discount_amount'], 40.0)

    def test_validate_promo_code_api_invalid(self):
        """Test invalid promo code validation via API"""
        self.client.force_login(self.user)
        
        data = {
            'promo_code': 'INVALID',
            'booking_amount': 200.0,
            'turf_id': self.turf.id
        }
        
        response = self.client.post(
            '/promotions/api/validate-promo-code/',
            data=data,
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertFalse(result['valid'])
        self.assertIn('Invalid promo code', result['error'])

    def test_get_available_promo_codes_api(self):
        """Test getting available promo codes via API"""
        self.client.force_login(self.user)
        
        response = self.client.get(f'/promotions/api/available-promo-codes/?turf_id={self.turf.id}')
        
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertIn('promo_codes', result)
        self.assertEqual(len(result['promo_codes']), 1)
        self.assertEqual(result['promo_codes'][0]['code'], 'API20')


class PromoCodeIntegrationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='integrationuser',
            email='integration@example.com',
            password='testpass123'
        )
        
        self.category = PromotionCategory.objects.create(
            name='Integration Category',
            color='#0000FF',
            icon='🔧'
        )
        
        self.turf = Turf.objects.create(
            name='Integration Turf',
            location='Integration Location',
            owner=self.user
        )
        
        # Create multiple promo codes for testing
        self.promo_codes = []
        codes_data = [
            ('INTEGRATION10', 'percentage', 10.0, 50.0),
            ('INTEGRATION50', 'fixed', 50.0, None),
            ('INTEGRATION25', 'percentage', 25.0, 200.0),
        ]
        
        for code, discount_type, discount_value, max_discount in codes_data:
            promo = PromoCode.objects.create(
                code=code,
                title=f'Integration {code}',
                category=self.category,
                discount_type=discount_type,
                discount_value=Decimal(str(discount_value)),
                max_discount=Decimal(str(max_discount)) if max_discount else None,
                max_uses=20,
                max_uses_per_user=3,
                min_booking_amount=Decimal('50.00'),
                start_date=timezone.now(),
                end_date=timezone.now() + timedelta(days=30),
                created_by=self.user
            )
            self.promo_codes.append(promo)

    def test_payment_page_promo_code_integration(self):
        """Test promo code integration on payment page"""
        self.client.force_login(self.user)
        
        # Test getting available promo codes
        response = self.client.get(f'/promotions/api/available-promo-codes/?turf_id={self.turf.id}')
        self.assertEqual(response.status_code, 200)
        
        result = response.json()
        self.assertEqual(len(result['promo_codes']), 3)
        
        # Test validating a promo code
        data = {
            'promo_code': 'INTEGRATION10',
            'booking_amount': 200.0,
            'turf_id': self.turf.id
        }
        
        response = self.client.post(
            '/promotions/api/validate-promo-code/',
            data=data,
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertTrue(result['valid'])
        self.assertEqual(result['discount_amount'], 20.0)  # 10% of 200

    def test_promo_code_edge_cases(self):
        """Test edge cases for promo codes"""
        self.client.force_login(self.user)
        
        # Test with exact minimum amount
        data = {
            'promo_code': 'INTEGRATION10',
            'booking_amount': 50.0,  # Exact minimum
            'turf_id': self.turf.id
        }
        
        response = self.client.post(
            '/promotions/api/validate-promo-code/',
            data=data,
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertTrue(result['valid'])
        self.assertEqual(result['discount_amount'], 5.0)  # 10% of 50
        
        # Test with amount below minimum
        data['booking_amount'] = 40.0
        
        response = self.client.post(
            '/promotions/api/validate-promo-code/',
            data=data,
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertFalse(result['valid'])
        self.assertIn('Minimum booking amount', result['error'])

    def test_promo_code_max_discount_cap(self):
        """Test that percentage discounts are capped at max_discount"""
        self.client.force_login(self.user)
        
        # Test with amount that would exceed max_discount
        data = {
            'promo_code': 'INTEGRATION25',
            'booking_amount': 1000.0,  # 25% would be 250, but max is 200
            'turf_id': self.turf.id
        }
        
        response = self.client.post(
            '/promotions/api/validate-promo-code/',
            data=data,
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertTrue(result['valid'])
        self.assertEqual(result['discount_amount'], 200.0)  # Capped at max_discount
