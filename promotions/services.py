from django.db import transaction
from django.db import models
from django.utils import timezone
from decimal import Decimal
from .models import PromoCode, PromoCodeUsage


class PromoCodeService:
    """Service class for promo code operations"""
    
    def validate_promo_code(self, code, user, booking_amount=0, turf_id=None):
        """
        Validate a promo code for a user and booking amount
        
        Args:
            code (str): The promo code to validate
            user (User): The user trying to use the code
            booking_amount (float or Decimal): The total booking amount
            turf_id (int): The turf ID for validation
            
        Returns:
            dict: Validation result with success status and details
        """
        try:
            promo_code = PromoCode.objects.get(code=code.upper())
        except PromoCode.DoesNotExist:
            return {
                'valid': False,
                'error': 'Invalid promo code',
                'code': code
            }
        
        # Convert booking_amount to Decimal for consistent calculations
        booking_amount = Decimal(str(booking_amount))
        
        # Check if code is active and not expired
        if not promo_code.is_valid:
            if promo_code.is_expired:
                return {
                    'valid': False,
                    'error': 'This promo code has expired',
                    'code': code
                }
            else:
                return {
                    'valid': False,
                    'error': 'This promo code is not active',
                    'code': code
                }
        
        # Check minimum booking amount
        if booking_amount < promo_code.min_booking_amount:
            return {
                'valid': False,
                'error': f'Minimum booking amount of Rs.{promo_code.min_booking_amount} required',
                'code': code
            }
        
        # Check if code has reached max uses
        if promo_code.total_uses >= promo_code.max_uses:
            return {
                'valid': False,
                'error': 'This promo code has reached its usage limit',
                'code': code
            }
        
        # Check user usage limit
        user_usage_count = PromoCodeUsage.objects.filter(
            promo_code=promo_code,
            user=user,
            is_valid=True
        ).count()
        
        if user_usage_count >= promo_code.max_uses_per_user:
            return {
                'valid': False,
                'error': f'You have already used this code {user_usage_count} times',
                'code': code
            }
        
        # Check turf applicability
        if promo_code.applicable_turfs.exists() and turf_id:
            if not promo_code.applicable_turfs.filter(id=turf_id).exists():
                return {
                    'valid': False,
                    'error': 'This promo code is not valid for this turf',
                    'code': code
                }
        
        # Calculate discount
        discount_amount = promo_code.calculate_discount(booking_amount)
        
        if discount_amount <= 0:
            return {
                'valid': False,
                'error': 'No discount applicable for this booking amount',
                'code': code
            }
        
        return {
            'valid': True,
            'promo_code': {
                'id': promo_code.id,
                'code': promo_code.code,
                'title': promo_code.title,
                'description': promo_code.description,
                'discount_type': promo_code.discount_type,
                'discount_value': float(promo_code.discount_value),
                'max_discount': float(promo_code.max_discount) if promo_code.max_discount else None,
            },
            'discount_amount': float(discount_amount),
            'final_amount': float(booking_amount - discount_amount),
            'original_amount': float(booking_amount)
        }
    
    @transaction.atomic
    def apply_promo_code(self, code, user, booking, booking_amount):
        """
        Apply a promo code to a booking
        
        Args:
            code (str): The promo code to apply
            user (User): The user applying the code
            booking (Booking): The booking object
            booking_amount (Decimal): The total booking amount
            
        Returns:
            dict: Application result with success status and details
        """
        # Get turf ID safely
        turf_id = None
        if hasattr(booking, 'turf') and booking.turf:
            turf_id = booking.turf.id
        elif hasattr(booking, 'turf_id'):
            turf_id = booking.turf_id
        
        validation_result = self.validate_promo_code(code, user, booking_amount, turf_id)
        
        if not validation_result['valid']:
            return validation_result
        
        promo_code = PromoCode.objects.get(code=code.upper())
        discount_amount = Decimal(str(validation_result['discount_amount']))
        final_amount = Decimal(str(validation_result['final_amount']))
        
        # Create usage record
        usage = PromoCodeUsage.objects.create(
            promo_code=promo_code,
            user=user,
            booking=booking,
            discount_amount=discount_amount,
            original_amount=Decimal(str(booking_amount)),
            final_amount=final_amount
        )
        
        return {
            'success': True,
            'usage_id': usage.id,
            'discount_amount': float(discount_amount),
            'final_amount': float(final_amount),
            'original_amount': float(booking_amount),
            'promo_code': validation_result['promo_code']
        }
    
    def get_user_promo_codes(self, user, turf_id=None):
        """
        Get available promo codes for a user
        
        Args:
            user (User): The user
            turf_id (int): Optional turf ID for filtering
            
        Returns:
            QuerySet: Available promo codes
        """
        now = timezone.now()
        codes = PromoCode.objects.filter(
            is_active=True,
            status='active',
            start_date__lte=now,
            end_date__gte=now
        )
        
        if turf_id:
            codes = codes.filter(
                models.Q(applicable_turfs__id=turf_id) | models.Q(applicable_turfs__isnull=True)
            )
        
        return codes.distinct()
    
    def get_promo_code_stats(self, promo_code):
        """
        Get statistics for a promo code
        
        Args:
            promo_code (PromoCode): The promo code
            
        Returns:
            dict: Statistics
        """
        usage_count = promo_code.total_uses
        total_discount = promo_code.total_discount_given
        remaining_uses = max(0, promo_code.max_uses - usage_count)
        
        return {
            'usage_count': usage_count,
            'total_discount': float(total_discount),
            'remaining_uses': remaining_uses,
            'is_fully_used': usage_count >= promo_code.max_uses,
            'is_expired': promo_code.is_expired,
            'is_active': promo_code.is_valid
        }