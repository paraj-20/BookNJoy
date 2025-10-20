from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal

class PromotionCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default='#3B82F6', help_text='Hex color code')
    icon = models.CharField(max_length=50, default='🏷️', help_text='Emoji or icon name')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Promotion Categories'
        ordering = ['name']
    
    def __str__(self):
        return self.name

class PromoCode(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('expired', 'Expired'),
        ('suspended', 'Suspended'),
    ]
    
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
        ('free_slot', 'Free Slot'),
        ('buy_one_get_one', 'Buy One Get One'),
    ]
    
    code = models.CharField(max_length=50, unique=True, help_text='Unique promo code')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(PromotionCategory, on_delete=models.CASCADE, related_name='promo_codes', null=True, blank=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2, help_text='Percentage or fixed amount')
    max_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text='Maximum discount amount for percentage discounts')
    max_uses = models.PositiveIntegerField(default=1, help_text='Maximum times this code can be used')
    max_uses_per_user = models.PositiveIntegerField(default=1, help_text='Maximum times a user can use this code')
    min_booking_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text='Minimum booking amount required')
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    applicable_turfs = models.ManyToManyField('booking.Turf', blank=True, help_text='Leave empty for all turfs')
    applicable_sport_categories = models.ManyToManyField('booking.SportCategory', blank=True, help_text='Leave empty for all sports')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_promo_codes', null=True, blank=True)
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.code} - {self.title}"
    
    @property
    def is_valid(self):
        now = timezone.now()
        return (self.is_active and 
                self.status == 'active' and
                now >= self.start_date and 
                now <= self.end_date)
    
    @property
    def is_expired(self):
        return timezone.now() > self.end_date
    
    @property
    def total_uses(self):
        return self.usage.count()
    
    @property
    def total_discount_given(self):
        return self.usage.aggregate(total=models.Sum('discount_amount'))['total'] or Decimal('0.00')
    
    def calculate_discount(self, booking_amount):
        """Calculate discount amount for given booking amount"""
        if not self.is_valid:
            return Decimal('0.00')
        
        # Convert booking_amount to Decimal for consistent calculations
        booking_amount = Decimal(str(booking_amount))
        
        if booking_amount < self.min_booking_amount:
            return Decimal('0.00')
        
        if self.discount_type == 'percentage':
            discount = (booking_amount * self.discount_value) / Decimal('100')
            if self.max_discount:
                discount = min(discount, self.max_discount)
            return discount
        elif self.discount_type == 'fixed':
            return min(self.discount_value, booking_amount)
        elif self.discount_type == 'free_slot':
            # For free slot, we need to know the slot price - this would be handled in the service
            return Decimal('0.00')
        elif self.discount_type == 'buy_one_get_one':
            # BOGO logic would be handled in the service
            return Decimal('0.00')
        
        return Decimal('0.00')

class PromoCodeUsage(models.Model):
    promo_code = models.ForeignKey(PromoCode, on_delete=models.CASCADE, related_name='usage')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='promo_code_usage')
    booking = models.ForeignKey('booking.Booking', on_delete=models.CASCADE, related_name='promo_code_usage')
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2)
    original_amount = models.DecimalField(max_digits=10, decimal_places=2)
    final_amount = models.DecimalField(max_digits=10, decimal_places=2)
    used_at = models.DateTimeField(auto_now_add=True)
    is_valid = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-used_at']
    
    def __str__(self):
        return f"{self.promo_code.code} used by {self.user.username} on {self.used_at}"

# class ReferralProgram(models.Model):
#     REWARD_TYPE_CHOICES = [
#         ('percentage', 'Percentage'),
#         ('fixed', 'Fixed Amount'),
#         ('free_slot', 'Free Slot'),
#     ]
    
#     name = models.CharField(max_length=200)
#     description = models.TextField()
#     reward_type = models.CharField(max_length=20, choices=REWARD_TYPE_CHOICES)
#     reward_value = models.DecimalField(max_digits=10, decimal_places=2)
#     min_referrals_for_reward = models.PositiveIntegerField(default=1)
#     referrer_reward = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     referee_reward = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     max_rewards_per_user = models.PositiveIntegerField(default=1)
#     is_active = models.BooleanField(default=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         ordering = ['-created_at']
    
#     def __str__(self):
#         return self.name
    
#     @property
#     def total_referrals(self):
#         return self.referrals.count()
    
#     @property
#     def total_rewards_given(self):
#         return self.rewards.aggregate(total=models.Sum('reward_value'))['total'] or Decimal('0.00')

# class ReferralCode(models.Model):
#     user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referral_codes')
#     program = models.ForeignKey(ReferralProgram, on_delete=models.CASCADE, related_name='referral_codes')
#     code = models.CharField(max_length=50, unique=True)
#     is_active = models.BooleanField(default=True)
#     total_uses = models.PositiveIntegerField(default=0)
#     total_rewards_earned = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         ordering = ['-created_at']
    
#     def __str__(self):
#         return f"{self.code} - {self.user.username}"
    
#     def save(self, *args, **kwargs):
#         if not self.code:
#             self.code = f"REF{self.user.id}{timezone.now().strftime('%Y%m%d%H%M%S')}"
#         super().save(*args, **kwargs)

# class Referral(models.Model):
#     STATUS_CHOICES = [
#         ('pending', 'Pending'),
#         ('completed', 'Completed'),
#         ('cancelled', 'Cancelled'),
#     ]
    
#     referrer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referrals_made')
#     referee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referrals_received')
#     referral_code = models.ForeignKey(ReferralCode, on_delete=models.CASCADE, related_name='referrals')
#     program = models.ForeignKey(ReferralProgram, on_delete=models.CASCADE, related_name='referrals')
#     status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
#     reward_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         ordering = ['-created_at']
    
#     def __str__(self):
#         return f"{self.referrer.username} → {self.referee.username}"

# class Reward(models.Model):
#     STATUS_CHOICES = [
#         ('pending', 'Pending'),
#         ('credited', 'Credited'),
#         ('expired', 'Expired'),
#         ('cancelled', 'Cancelled'),
#     ]
    
#     REWARD_TYPE_CHOICES = [
#         ('referral', 'Referral'),
#         ('promo_code', 'Promo Code'),
#         ('special_offer', 'Special Offer'),
#     ]
    
#     user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rewards')
#     referral = models.ForeignKey(Referral, on_delete=models.CASCADE, null=True, blank=True, related_name='rewards')
#     reward_type = models.CharField(max_length=20, choices=REWARD_TYPE_CHOICES)
#     reward_value = models.DecimalField(max_digits=10, decimal_places=2)
#     status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
#     expiry_date = models.DateTimeField(null=True, blank=True)
#     credited_at = models.DateTimeField(null=True, blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         ordering = ['-created_at']
    
#     def __str__(self):
#         return f"{self.user.username} - {self.reward_type} - Rs.{self.reward_value}"

# class SpecialOffer(models.Model):
#     OFFER_TYPE_CHOICES = [
#         ('percentage', 'Percentage Discount'),
#         ('fixed', 'Fixed Amount Discount'),
#         ('free_slot', 'Free Slot'),
#         ('buy_one_get_one', 'Buy One Get One'),
#     ]
    
#     title = models.CharField(max_length=200)
#     description = models.TextField()
#     offer_type = models.CharField(max_length=20, choices=OFFER_TYPE_CHOICES)
#     discount_value = models.DecimalField(max_digits=10, decimal_places=2, help_text='Percentage or fixed amount')
#     max_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
#     start_date = models.DateTimeField()
#     end_date = models.DateTimeField()
#     is_active = models.BooleanField(default=True)
#     applicable_turfs = models.ManyToManyField('booking.Turf', blank=True)
#     applicable_sport_categories = models.ManyToManyField('booking.SportCategory', blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         ordering = ['-created_at']
    
#     def __str__(self):
#         return self.title
    
#     @property
#     def is_valid(self):
#         now = timezone.now()
#         return (self.is_active and 
#                 now >= self.start_date and 
#                 now <= self.end_date)

# class UserWallet(models.Model):
#     user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet')
#     balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     total_earned = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     total_spent = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     is_active = models.BooleanField(default=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         ordering = ['-created_at']
    
#     def __str__(self):
#         return f"{self.user.username}'s Wallet - Rs.{self.balance}"
    
#     def add_funds(self, amount, source='manual'):
#         """Add funds to wallet"""
#         if amount > 0:
#             self.balance += amount
#             self.total_earned += amount
#             self.save()
#             WalletTransaction.objects.create(
#                 wallet=self,
#                 amount=amount,
#                 transaction_type='credit',
#                 source=source,
#                 balance_after=self.balance
#             )
#             return True
#         return False
    
#     def deduct_funds(self, amount, source='manual'):
#         """Deduct funds from wallet"""
#         if amount > 0 and self.balance >= amount:
#             self.balance -= amount
#             self.total_spent += amount
#             self.save()
#             WalletTransaction.objects.create(
#                 wallet=self,
#                 amount=amount,
#                 transaction_type='debit',
#                 source=source,
#                 balance_after=self.balance
#             )
#             return True
#         return False

# class WalletTransaction(models.Model):
#     TRANSACTION_TYPE_CHOICES = [
#         ('credit', 'Credit'),
#         ('debit', 'Debit'),
#     ]
    
#     SOURCE_CHOICES = [
#         ('manual', 'Manual'),
#         ('referral', 'Referral'),
#         ('promo_code', 'Promo Code'),
#         ('special_offer', 'Special Offer'),
#         ('refund', 'Refund'),
#     ]
    
#     wallet = models.ForeignKey(UserWallet, on_delete=models.CASCADE, related_name='transactions')
#     amount = models.DecimalField(max_digits=10, decimal_places=2)
#     transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES)
#     source = models.CharField(max_length=20, choices=SOURCE_CHOICES)
#     balance_after = models.DecimalField(max_digits=10, decimal_places=2)
#     reference = models.CharField(max_length=100, blank=True)
#     description = models.TextField(blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)
    
#     class Meta:
#         ordering = ['-created_at']
    
#     def __str__(self):
#         return f"{self.wallet.user.username} - {self.transaction_type} Rs.{self.amount}"
