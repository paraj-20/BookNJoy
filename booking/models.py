# booking/models.py
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import timedelta
import random
import string

# --------------------
# Roles / Profile
# --------------------
ROLE_CHOICES = (
    ('user', 'User'),
    ('owner', 'Owner'),
    ('admin', 'Admin'),
)

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    full_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=15, blank=True, help_text="Phone number for WhatsApp notifications")

    def __str__(self):
        return f"{self.user.username} ({self.role})"


# --------------------
# Twilio WhatsApp Settings
# --------------------
class TwilioWhatsAppSettings(models.Model):
    """Twilio WhatsApp configuration settings"""
    name = models.CharField(max_length=100, default="Default Settings")
    account_sid = models.CharField(max_length=200, blank=True, help_text="Twilio Account SID")
    auth_token = models.CharField(max_length=200, blank=True, help_text="Twilio Auth Token")
    whatsapp_number = models.CharField(max_length=50, default="whatsapp:+14155238886", help_text="Twilio WhatsApp number")
    test_phone_number = models.CharField(max_length=20, blank=True, help_text="Test phone number for WhatsApp testing (with country code)")
    is_active = models.BooleanField(default=True, help_text="Enable Twilio WhatsApp notifications")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Twilio WhatsApp Settings"
        verbose_name_plural = "Twilio WhatsApp Settings"
    
    def __str__(self):
        return f"Twilio WhatsApp Settings ({'Active' if self.is_active else 'Inactive'})"
    
    def save(self, *args, **kwargs):
        # Ensure only one active setting
        if self.is_active:
            TwilioWhatsAppSettings.objects.filter(is_active=True).exclude(id=self.id).update(is_active=False)
        super().save(*args, **kwargs)

@receiver(post_save, sender=User)
def _create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


# --------------------
# Owner Signup Requests
# --------------------
class OwnerSignupRequest(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]
    
    # Basic user info
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15, blank=True)
    
    # Business details
    business_name = models.CharField(max_length=200)
    business_address = models.TextField()
    business_phone = models.CharField(max_length=15)
    business_email = models.EmailField()
    
    # Location details
    city = models.CharField(max_length=100)
    area = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    
    # Additional info
    experience_years = models.PositiveIntegerField(default=0, help_text="Years of experience in the business")
    description = models.TextField(blank=True)
    
    # Status and tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    admin_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_owner_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Owner Signup Request'
        verbose_name_plural = 'Owner Signup Requests'
    
    def __str__(self):
        return f"{self.business_name} - {self.full_name} ({self.status})"
    
    def approve(self, admin_user):
        """Approve the owner signup request"""
        self.status = self.STATUS_APPROVED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.save()
    
    def reject(self, admin_user, notes=""):
        """Reject the owner signup request"""
        self.status = self.STATUS_REJECTED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.admin_notes = notes
        self.save()


# --------------------
# Categories
from django.db import models
from django.utils.text import slugify

class SportCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    # TEMP: not unique yet; allow NULL so multiple rows won't collide
    slug = models.SlugField(max_length=120, unique=True, blank=True, null=True)
    hero_image = models.URLField(blank=True)

    def save(self, *args, **kwargs):
        if not self.slug and self.name:
            base = slugify(self.name)
            # let the DB set it; uniqueness will be enforced after data migration
            self.slug = base
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


# --------------------
# Turf
# --------------------
class Turf(models.Model):
    owner = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='owned_turfs'
    )
    name = models.CharField(max_length=150)
    city = models.CharField(max_length=100, blank=True, null=True, help_text="City where the turf is located")
    location = models.CharField(max_length=255, help_text="Detailed address/location")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, help_text="Latitude coordinate")
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, help_text="Longitude coordinate")
    description = models.TextField(blank=True)
    default_price_per_hour = models.DecimalField(max_digits=8, decimal_places=2, default=800)
    advance_payment_percentage = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=20.00,
        help_text="Percentage of total amount required as advance payment (e.g., 20.00 for 20%)"
    )
    main_image = models.ImageField(upload_to="turfs/main/", blank=True, null=True)
    categories = models.ManyToManyField(SportCategory, related_name="turfs", blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=['city']),
            models.Index(fields=['latitude', 'longitude']),
        ]

    def __str__(self):
        return f"{self.name} - {self.city}"
    
    @property
    def effective_advance_payment_percentage(self):
        """Get the effective advance payment percentage, prioritizing the AdvancePaymentPercentage model"""
        try:
            if hasattr(self, 'advance_payment_settings') and self.advance_payment_settings.is_active:
                return float(self.advance_payment_settings.percentage)
        except:
            pass
        return float(self.advance_payment_percentage)

    def get_distance_from_coordinates(self, lat, lon):
        """Calculate distance from given coordinates using Haversine formula"""
        if not self.latitude or not self.longitude:
            return None
        
        from geopy.distance import geodesic
        try:
            # Convert DecimalField values to float for distance calculation
            lat_val = float(self.latitude) if self.latitude else 0.0
            lon_val = float(self.longitude) if self.longitude else 0.0
            turf_coords = (lat_val, lon_val)
            user_coords = (float(lat), float(lon))
            distance = geodesic(turf_coords, user_coords).kilometers
            return round(distance, 2)
        except (ValueError, TypeError):
            return None

    def get_formatted_location(self):
        """Get formatted location string"""
        if self.city and self.location:
            return f"{self.location}, {self.city}"
        return self.location or self.city or "Location not specified"
    
    def get_average_rating(self):
        """Get average rating from all approved reviews"""
        from django.db.models import Avg
        avg_rating = self.reviews.filter(is_approved=True).aggregate(
            avg_rating=Avg('rating')
        )['avg_rating']
        return round(avg_rating, 1) if avg_rating else None
    
    def get_review_count(self):
        """Get total number of approved reviews"""
        return self.reviews.filter(is_approved=True).count()
    
    def get_rating_distribution(self):
        """Get distribution of ratings (1-5 stars)"""
        from django.db.models import Count
        distribution = {}
        for rating in range(1, 6):
            count = self.reviews.filter(is_approved=True, rating=rating).count()
            distribution[rating] = count
        return distribution
    
    def get_recent_reviews(self, limit=5):
        """Get recent approved reviews"""
        return self.reviews.filter(is_approved=True).order_by('-created_at')[:limit]
    
    def get_featured_reviews(self, limit=3):
        """Get featured reviews"""
        return self.reviews.filter(is_approved=True, is_featured=True).order_by('-created_at')[:limit]
    
    def can_user_review(self, user):
        """Check if user can review this turf (has completed bookings)"""
        if not user or not user.is_authenticated:
            return False
        
        # Check if user already reviewed this turf
        if self.reviews.filter(user=user).exists():
            return False
        
        # Check if user has completed bookings for this turf
        from django.db.models import Q
        completed_bookings = Booking.objects.filter(
            Q(user=user, slot__turf=self, status=Booking.STATUS_PAID)
        ).exists()
        
        return completed_bookings


# --------------------
# New Models for Multi-Unit System
# --------------------
class TurfUnit(models.Model):
    """Individual playing units within a turf (e.g., Court 1, Court 2)"""
    turf = models.ForeignKey(Turf, on_delete=models.CASCADE, related_name='turf_units')
    name = models.CharField(max_length=100, help_text="e.g., Court 1, Court 2, Field A")
    description = models.TextField(blank=True, help_text="Additional details about this unit")
    image = models.ImageField(upload_to='turf_units/', blank=True, null=True, help_text="Image of this unit")
    is_active = models.BooleanField(default=True, help_text="Whether this unit is available for booking")
    order = models.PositiveIntegerField(default=0, help_text="Display order")
    
    class Meta:
        ordering = ['order', 'name']
        unique_together = ['turf', 'name']
        verbose_name = "Turf Unit"
        verbose_name_plural = "Turf Units"
    
    def __str__(self):
        return f"{self.turf.name} - {self.name}"
    
    @property
    def display_name(self):
        """Get display name for the unit"""
        return self.name


class Session(models.Model):
    """Time sessions for pricing and availability"""
    SESSION_CHOICES = [
        ('morning', 'Morning (06:00-12:00)'),
        ('afternoon', 'Afternoon (12:00-18:00)'),
        ('night', 'Night (18:00-06:00)'),
    ]
    
    name = models.CharField(max_length=20, choices=SESSION_CHOICES, unique=True)
    start_time = models.TimeField(help_text="Session start time")
    end_time = models.TimeField(help_text="Session end time")
    is_active = models.BooleanField(default=True, help_text="Whether this session is active")
    
    class Meta:
        ordering = ['start_time']
        verbose_name = "Session"
        verbose_name_plural = "Sessions"
    
    def __str__(self):
        return self.get_name_display()
    
    @classmethod
    def get_default_sessions(cls):
        """Get or create default sessions"""
        defaults = {
            'morning': {'start_time': '06:00', 'end_time': '12:00'},
            'afternoon': {'start_time': '12:00', 'end_time': '18:00'},
            'night': {'start_time': '18:00', 'end_time': '06:00'},
        }
        
        sessions = {}
        for name, times in defaults.items():
            session, created = cls.objects.get_or_create(
                name=name,
                defaults=times
            )
            sessions[name] = session
        
        return sessions
    
    def get_time_category(self, time):
        """
        Get the time category for a given time
        Args:
            time: datetime.time object
        Returns:
            str: 'morning', 'afternoon', or 'night'
        """
        hour = time.hour
        
        if 6 <= hour < 12:
            return 'morning'
        elif 12 <= hour < 18:
            return 'afternoon'
        else:  # 18:00 to 05:59
            return 'night'


class DayType(models.Model):
    """Day type for pricing (weekday/weekend)"""
    name = models.CharField(max_length=20, unique=True, help_text="e.g., weekday, weekend")
    description = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True, help_text="Whether this day type is active")
    
    class Meta:
        verbose_name = "Day Type"
        verbose_name_plural = "Day Types"
    
    def __str__(self):
        return self.name
    
    @classmethod
    def get_default_day_types(cls):
        """Get or create default day types"""
        defaults = [
            {'name': 'weekday', 'description': 'Monday to Friday'},
            {'name': 'weekend', 'description': 'Saturday and Sunday'},
        ]
        
        day_types = {}
        for data in defaults:
            day_type, created = cls.objects.get_or_create(
                name=data['name'],
                defaults=data
            )
            day_types[data['name']] = day_type
        
        return day_types


class PricingMatrix(models.Model):
    """Pricing matrix for unit × session × day_type combinations"""
    unit = models.ForeignKey(TurfUnit, on_delete=models.CASCADE, related_name='pricing')
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='pricing')
    day_type = models.ForeignKey(DayType, on_delete=models.CASCADE, related_name='pricing')
    price = models.DecimalField(max_digits=8, decimal_places=2, default=1000, help_text="Price for this combination")
    is_active = models.BooleanField(default=True, help_text="Whether this pricing is active")
    
    class Meta:
        unique_together = ['unit', 'session', 'day_type']
        verbose_name = "Pricing Matrix"
        verbose_name_plural = "Pricing Matrix"
        indexes = [
            models.Index(fields=['unit', 'session', 'day_type']),
        ]
    
    def __str__(self):
        session_name = self.session.get_name_display() if self.session else "Unknown Session"
        day_type_name = self.day_type.name if self.day_type else "Unknown Day Type"
        return f"{self.unit.name} - {session_name} - {day_type_name}: Rs{self.price}"
    
    @classmethod
    def get_effective_price(cls, unit, session, day_type, slot_price=None):
        """
        Get effective price for a slot, considering manual override
        Args:
            unit: TurfUnit instance
            session: Session instance
            day_type: DayType instance
            slot_price: Manual price override (if any)
        
        Returns:
            Decimal: Effective price
        """
        # If manual price is set, it takes precedence
        if slot_price is not None:
            return slot_price
        
        # Get price from matrix
        try:
            pricing = cls.objects.get(
                unit=unit,
                session=session,
                day_type=day_type,
                is_active=True
            )
            return pricing.price
        except cls.DoesNotExist:
            # Fallback to turf's default price
            return unit.turf.default_price_per_hour
    
    @classmethod
    def get_price_by_time_and_day(cls, unit, time, date):
        """
        Get price for a unit at a specific time and date
        Args:
            unit: TurfUnit instance
            time: datetime.time object
            date: datetime.date object
        Returns:
            Decimal: Price for the slot
        """
        from datetime import datetime
        
        # Get day type (weekday/weekend)
        day_type_name = 'weekend' if date.weekday() >= 5 else 'weekday'
        
        # Get time category
        hour = time.hour
        if 6 <= hour < 12:
            session_name = 'morning'
        elif 12 <= hour < 18:
            session_name = 'afternoon'
        else:  # 18:00 to 05:59
            session_name = 'night'
        
        try:
            # Get the session and day type objects
            session = Session.objects.get(name=session_name)
            day_type = DayType.objects.get(name=day_type_name)
            
            # Get pricing
            pricing = cls.objects.get(
                unit=unit,
                session=session,
                day_type=day_type,
                is_active=True
            )
            return pricing.price
        except (Session.DoesNotExist, DayType.DoesNotExist, cls.DoesNotExist):
            # Fallback to turf's default price
            return unit.turf.default_price_per_hour


# --------------------
# Slots (date-wise + start/end times)
# --------------------
class Slot(models.Model):
    turf = models.ForeignKey(Turf, on_delete=models.CASCADE, related_name='slots')
    unit = models.ForeignKey(TurfUnit, on_delete=models.CASCADE, related_name='slots', null=True, blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    price = models.DecimalField(max_digits=8, decimal_places=2)
    is_booked = models.BooleanField(default=False, help_text="Whether this slot is booked")
    # Track if slot is temporarily held for payment
    is_held = models.BooleanField(default=False, help_text="Whether this slot is temporarily held")
    held_until = models.DateTimeField(null=True, blank=True)
    
    # New fields for session and day type
    session = models.ForeignKey(Session, on_delete=models.SET_NULL, null=True, blank=True, related_name='slots')
    day_type = models.ForeignKey(DayType, on_delete=models.SET_NULL, null=True, blank=True, related_name='slots')

    class Meta:
        unique_together = ('turf', 'unit', 'date', 'start_time')
        indexes = [models.Index(fields=['turf', 'date']), models.Index(fields=['unit', 'date'])]
        ordering = ['date', 'start_time']

    def __str__(self):
        unit_name = f" - {self.unit.name}" if self.unit else ""
        return f"{self.turf.name}{unit_name} {self.date} {self.start_time}-{self.end_time}"

    def save(self, *args, **kwargs):
        """Auto-populate session and day_type if not set"""
        if not self.session:
            self.session = self._get_session_from_time()
        if not self.day_type:
            self.day_type = self._get_day_type_from_date()
        super().save(*args, **kwargs)
    
    def _get_session_from_time(self):
        """Determine session based on start time"""
        from datetime import time
        
        start = self.start_time
        # Ensure start is a time object
        if isinstance(start, str):
            try:
                from datetime import datetime
                start = datetime.strptime(start, '%H:%M:%S').time()
            except ValueError:
                # Default to morning if parsing fails
                return Session.objects.filter(name='morning').first()
        
        if time(5, 0) <= start < time(12, 0):
            return Session.objects.filter(name='morning').first()
        elif time(12, 0) <= start < time(17, 0):
            return Session.objects.filter(name='afternoon').first()
        elif time(17, 0) <= start < time(21, 0):
            return Session.objects.filter(name='evening').first()
        else:  # 21:00-05:00
            return Session.objects.filter(name='night').first()
    
    def _get_day_type_from_date(self):
        """Determine day type based on date"""
        # Monday = 0, Sunday = 6
        date_obj = self.date
        # Ensure date is a date object
        if isinstance(date_obj, str):
            try:
                from datetime import datetime
                date_obj = datetime.strptime(date_obj, '%Y-%m-%d').date()
            except ValueError:
                # Default to weekday if parsing fails
                return DayType.objects.filter(name='weekday').first()
        
        # Monday = 0, Sunday = 6
        weekday = date_obj.weekday()
        if weekday < 5:  # Monday to Friday
            return DayType.objects.filter(name='weekday').first()
        else:  # Saturday and Sunday
            return DayType.objects.filter(name='weekend').first()
    
    @property
    def effective_price(self):
        """Get effective price considering manual override and pricing matrix"""
        if self.unit and self.session and self.day_type:
            return PricingMatrix.get_effective_price(
                self.unit, 
                self.session, 
                self.day_type, 
                self.price
            )
        return self.price

    def hold_slot(self, minutes=7):
        """Temporarily hold slot for payment"""
        self.is_held = True
        self.held_until = timezone.now() + timedelta(minutes=minutes)
        self.save(update_fields=['is_held', 'held_until'])

    def release_slot(self):
        """Release slot from hold"""
        self.is_held = False
        self.held_until = None
        self.save(update_fields=['is_held', 'held_until'])
    
    @property
    def duration(self):
        """Calculate slot duration in hours"""
        from datetime import datetime, timedelta
        
        # Convert times to datetime objects for calculation
        start_dt = datetime.combine(self.date, self.start_time)
        end_dt = datetime.combine(self.date, self.end_time)
        
        # Handle case where end time is next day
        if end_dt <= start_dt:
            end_dt += timedelta(days=1)
        
        # Calculate duration in hours
        duration = end_dt - start_dt
        return duration.total_seconds() / 3600

    def confirm_booking(self):
        """Confirm slot as permanently booked"""
        self.is_booked = True
        self.is_held = False
        self.held_until = None
        self.save(update_fields=['is_booked', 'is_held', 'held_until'])

    @property
    def duration(self):
        """Calculate slot duration in hours"""
        from datetime import datetime, timedelta
        
        # Convert times to datetime objects for calculation
        start_dt = datetime.combine(self.date, self.start_time)
        end_dt = datetime.combine(self.date, self.end_time)
        
        # Handle case where end time is next day
        if end_dt <= start_dt:
            end_dt += timedelta(days=1)
        
        # Calculate duration in hours
        duration = end_dt - start_dt
        return duration.total_seconds() / 3600
    
    @property
    def is_available(self):
        """Check if slot is available for booking"""
        if self.is_booked:
            return False
        # If slot is held (blocked by owner), it's not available
        # Check if held_until is set and in the future (temporary hold) OR if is_held is True (permanent block)
        if self.is_held:
            if self.held_until:
                # Temporary hold - check if it's still valid
                if self.held_until > timezone.now():
                    return False
            else:
                # Permanent block by owner (held_until is None)
                return False
        return True
    
    def has_offline_booking(self):
        """Check if slot has any confirmed offline bookings"""
        return self.offline_bookings.filter(status=OfflineBooking.STATUS_CONFIRMED).exists() or \
               self.offline_booking_groups.filter(status=OfflineBooking.STATUS_CONFIRMED).exists()
    
    def get_booking_type(self):
        """Get the type of booking for this slot"""
        if self.bookings.filter(status=Booking.STATUS_PAID).exists():
            return "Online Booking"
        elif self.has_offline_booking():
            return "Offline Booking"
        elif self.is_held and self.held_until and self.held_until > timezone.now():
            return "Held"
        else:
            return "Available"

    def cleanup_expired_hold(self):
        """Clean up expired hold"""
        if self.is_held and self.held_until and self.held_until <= timezone.now():
            self.release_slot()
            return True
        return False


# --------------------
# Enhanced Payment Model
# --------------------
class Payment(models.Model):
    """Enhanced payment model with real-time tracking"""
    STATUS_PENDING = "pending"
    STATUS_PROCESSING = "processing"
    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"
    STATUS_CANCELLED = "cancelled"
    STATUS_EXPIRED = "expired"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_SUCCESS, "Success"),
        (STATUS_FAILED, "Failed"),
        (STATUS_CANCELLED, "Cancelled"),
        (STATUS_EXPIRED, "Expired"),
    ]

    PROVIDER_CHOICES = [
        ('phonepe', 'PhonePe'),
        ('demo', 'Demo'),
    ]

    # Payment details
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES, default='phonepe')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    
    # External payment references
    external_payment_id = models.CharField(max_length=255, blank=True, null=True)
    reference = models.CharField(max_length=128, blank=True, unique=True)
    
    # Payment metadata
    meta = models.JSONField(blank=True, null=True)
    error_message = models.TextField(blank=True)
    
    # Promo code information
    promo_code = models.CharField(max_length=50, blank=True, help_text="Promo code applied if any")
    promo_discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Discount amount from promo code")
    original_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Original amount before promo discount")
    
    # Advance payment information
    payment_type = models.CharField(max_length=20, choices=[('full', 'Full Payment'), ('advance', 'Advance Payment')], default='full', help_text="Type of payment made")
    advance_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Percentage of advance payment (e.g., 30.00 for 30%)")
    advance_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Total advance amount before discount")
    venue_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Amount to be paid at venue")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    # User who made the payment
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['external_payment_id']),
            models.Index(fields=['reference']),
        ]

    def __str__(self):
        return f"{self.provider}:{self.reference or 'no-ref'} {self.amount} {self.currency} [{self.status}]"

    def set_expiry(self, minutes=7):
        """Set payment expiry time"""
        self.expires_at = timezone.now() + timedelta(minutes=minutes)
        self.save(update_fields=['expires_at'])

    def is_expired(self):
        """Check if payment has expired"""
        return self.expires_at and self.expires_at <= timezone.now()

    def mark_processing(self):
        """Mark payment as processing"""
        self.status = self.STATUS_PROCESSING
        self.save(update_fields=['status'])

    def mark_success(self, external_id=None):
        """Mark payment as successful"""
        self.status = self.STATUS_SUCCESS
        if external_id:
            self.external_payment_id = external_id
        self.save(update_fields=['status', 'external_payment_id'])

    def mark_failed(self, error_msg=""):
        """Mark payment as failed"""
        self.status = self.STATUS_FAILED
        self.error_message = error_msg
        self.save(update_fields=['status', 'error_message'])

    def mark_cancelled(self):
        """Mark payment as cancelled"""
        self.status = self.STATUS_CANCELLED
        self.save(update_fields=['status'])

    def mark_expired(self):
        """Mark payment as expired"""
        self.status = self.STATUS_EXPIRED
        self.save(update_fields=['status'])


# --------------------
# Enhanced Booking Model
# --------------------
class Booking(models.Model):
    STATUS_PENDING = "pending"     # hold (awaiting payment)
    STATUS_PAID = "paid"
    STATUS_CANCELLED = "cancelled"
    STATUS_EXPIRED = "expired"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PAID, "Paid"),
        (STATUS_CANCELLED, "Cancelled"),
        (STATUS_EXPIRED, "Expired"),
    ]

    slot = models.ForeignKey('booking.Slot', on_delete=models.PROTECT, related_name='bookings')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_PENDING)

    # Enhanced payment tracking
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings')
    
    # When a pending booking should auto-expire
    hold_expires_at = models.DateTimeField(null=True, blank=True)
    
    # Booking metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['slot', 'status']),
        ]

    def __str__(self):
        return f"{self.slot.turf.name} - {self.slot.date} {self.slot.start_time} ({self.status})"

    def activate_hold(self, minutes=7):
        """Activate hold for payment"""
        self.hold_expires_at = timezone.now() + timedelta(minutes=minutes)
        self.status = self.STATUS_PENDING
        self.save(update_fields=['hold_expires_at', 'status'])
        # Also hold the slot
        self.slot.hold_slot(minutes)

    def mark_paid(self, payment):
        """Mark booking as paid"""
        self.payment = payment
        self.status = self.STATUS_PAID
        self.hold_expires_at = None
        self.save(update_fields=['payment', 'status', 'hold_expires_at'])
        # Confirm the slot booking
        self.slot.confirm_booking()

    def expire_if_needed(self):
        """Check and expire if hold has expired"""
        if (self.status == self.STATUS_PENDING and 
            self.hold_expires_at and 
            self.hold_expires_at <= timezone.now()):
            self.status = self.STATUS_EXPIRED
            self.save(update_fields=['status'])
            # Release the slot
            self.slot.release_slot()
            return True
        return False

    def cancel_booking(self):
        """Cancel the booking"""
        self.status = self.STATUS_CANCELLED
        self.save(update_fields=['status'])
        # Release the slot if it was held
        if self.slot.is_held:
            self.slot.release_slot()

    @property
    def is_active(self):
        """Check if booking is active (paid and not expired)"""
        return self.status == self.STATUS_PAID

    @property
    def time_until_expiry(self):
        """Get time remaining until hold expires"""
        if self.hold_expires_at and self.status == self.STATUS_PENDING:
            # Ensure we're working with datetime objects
            hold_time = self.hold_expires_at
            if hasattr(hold_time, 'date'):  # It's a datetime object
                remaining = hold_time - timezone.now()
            else:  # It's a DateTimeField, get the actual value
                remaining = hold_time - timezone.now()
            if remaining.total_seconds() > 0:
                return remaining
        return None


# --------------------
# Offline Booking Model
# --------------------
class OfflineBooking(models.Model):
    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_CANCELLED = "cancelled"
    
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_CONFIRMED, "Confirmed"),
        (STATUS_CANCELLED, "Cancelled"),
    ]
    
    # Basic booking info
    slot = models.ForeignKey('booking.Slot', on_delete=models.PROTECT, related_name='offline_bookings', null=True, blank=True)  # Keep for backward compatibility
    slots = models.ManyToManyField('booking.Slot', related_name='offline_booking_groups', blank=True)  # For multiple slots
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='offline_bookings')
    
    # Customer details (entered by owner)
    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=15, blank=True, null=True)
    
    # Pricing details
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    online_payment = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    venue_payment = models.DecimalField(max_digits=10, decimal_places=2)
    slot_prices = models.JSONField(default=dict, blank=True, help_text="Store individual slot prices as {slot_id: price}")
    
    # Status and tracking
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_PENDING)
    booking_reference = models.CharField(max_length=20, unique=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['owner', 'status']),
            models.Index(fields=['slot', 'status']),
            models.Index(fields=['booking_reference']),
        ]
    
    def __str__(self):
        return f"Offline Booking #{self.booking_reference} - {self.customer_name} ({self.slot.turf.name})"
    
    def save(self, *args, **kwargs):
        if not self.booking_reference:
            self.booking_reference = self.generate_booking_reference()
        super().save(*args, **kwargs)
    
    def generate_booking_reference(self):
        """Generate unique booking reference"""
        import random
        import string
        while True:
            ref = 'OFF' + ''.join(random.choices(string.digits, k=7))
            if not OfflineBooking.objects.filter(booking_reference=ref).exists():
                return ref
    
    def confirm_booking(self):
        """Confirm the offline booking"""
        self.status = self.STATUS_CONFIRMED
        self.confirmed_at = timezone.now()
        self.save(update_fields=['status', 'confirmed_at'])
        # Confirm all slot bookings
        for slot in self.get_all_slots():
            if hasattr(slot, 'confirm_booking'):
                slot.confirm_booking()
    
    def cancel_booking(self):
        """Cancel the offline booking"""
        self.status = self.STATUS_CANCELLED
        self.save(update_fields=['status'])
        # Release all slots and make them available again
        for slot in self.get_all_slots():
            slot.is_booked = False
            slot.is_held = False
            slot.held_until = None
            slot.save(update_fields=['is_booked', 'is_held', 'held_until'])
    
    @property
    def is_confirmed(self):
        return self.status == self.STATUS_CONFIRMED
    
    @property
    def formatted_amount(self):
        return f"Rs{self.total_amount:,.2f}"
    
    @property
    def formatted_online_payment(self):
        return f"Rs{self.online_payment:,.2f}"
    
    @property
    def formatted_venue_payment(self):
        return f"Rs{self.venue_payment:,.2f}"
    
    @classmethod
    def get_grouped_bookings(cls, customer_email, created_within_minutes=5):
        """
        Get offline bookings grouped by customer email and creation time.
        Groups bookings created within the specified minutes of each other.
        """
        from django.db.models import Q
        from datetime import timedelta
        
        # Get all bookings for this customer
        bookings = cls.objects.filter(customer_email=customer_email).order_by('created_at')
        
        if not bookings.exists():
            return []
        
        # Group bookings by time proximity
        groups = []
        current_group = []
        
        for booking in bookings:
            if not current_group:
                current_group = [booking]
            else:
                # Check if this booking is within the time window of the last booking in current group
                last_booking = current_group[-1]
                time_diff = booking.created_at - last_booking.created_at
                
                if time_diff <= timedelta(minutes=created_within_minutes):
                    current_group.append(booking)
                else:
                    # Start a new group
                    groups.append(current_group)
                    current_group = [booking]
        
        # Add the last group
        if current_group:
            groups.append(current_group)
        
        return groups
    
    def get_related_bookings(self, created_within_minutes=5):
        """
        Get all offline bookings related to this one (same customer, created around the same time).
        """
        from datetime import timedelta
        
        # Get bookings for the same customer created within the time window
        start_time = self.created_at - timedelta(minutes=created_within_minutes)
        end_time = self.created_at + timedelta(minutes=created_within_minutes)
        
        return OfflineBooking.objects.filter(
            customer_email=self.customer_email,
            created_at__gte=start_time,
            created_at__lte=end_time
        ).order_by('created_at')
    
    def get_total_amount_for_group(self):
        """
        Get the total amount for all related bookings in the same group.
        """
        related_bookings = self.get_related_bookings()
        return sum(booking.total_amount for booking in related_bookings)
    
    def get_all_slots_for_group(self):
        """
        Get all slots for related bookings in the same group.
        """
        related_bookings = self.get_related_bookings()
        return [booking.slot for booking in related_bookings]
    
    def get_primary_slot(self):
        """
        Get the primary slot (first slot or single slot) for display purposes.
        """
        if self.slots.exists():
            return self.slots.first()
        return self.slot
    
    def get_all_slots(self):
        """
        Get all slots for this booking (either from slots M2M or single slot).
        """
        if self.slots.exists():
            return self.slots.all().order_by('date', 'start_time')
        elif self.slot:
            return [self.slot]
        return []
    
    def get_slot_count(self):
        """
        Get the number of slots in this booking.
        """
        if self.slots.exists():
            return self.slots.count()
        elif self.slot:
            return 1
        return 0
    
    def is_multi_slot_booking(self):
        """
        Check if this is a multi-slot booking.
        """
        return self.get_slot_count() > 1
    
    def get_slot_price(self, slot):
        """
        Get the price for a specific slot used during booking creation.
        """
        if self.slot_prices and str(slot.id) in self.slot_prices:
            return self.slot_prices[str(slot.id)]
        # Fallback to slot's current price
        return float(slot.price) if slot.price else 0


# --------------------
# OTP Tokens (email OTP)
# --------------------
class OtpToken(models.Model):
    email = models.EmailField()
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=32, default='signup')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['email', 'purpose', '-created_at'])]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.email} [{self.purpose}] {self.code}"

    def is_expired(self):
        """Check if OTP has expired (10 minutes)"""
        from django.utils import timezone
        from datetime import timedelta
        # Ensure we're working with datetime objects
        created_time = self.created_at
        return timezone.now() > created_time + timedelta(minutes=10)


# --------------------
# Password Reset Tokens
# --------------------
class PasswordResetToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used = models.BooleanField(default=False, help_text="Whether this token has been used")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Password reset for {self.user.username}"

    def is_expired(self):
        """Check if token has expired (1 hour)"""
        from django.utils import timezone
        from datetime import timedelta
        # Ensure we're working with datetime objects
        created_time = self.created_at
        return timezone.now() > created_time + timedelta(hours=1)


# --------------------
# Login OTP Tokens
# --------------------
class LoginOtpToken(models.Model):
    email = models.EmailField()
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    attempts = models.PositiveIntegerField(default=0, help_text="Number of failed attempts")
    max_attempts = models.PositiveIntegerField(default=3, help_text="Maximum allowed attempts")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Login OTP for {self.email}"

    def is_expired(self):
        """Check if OTP has expired (10 minutes)"""
        from django.utils import timezone
        from datetime import timedelta
        # Ensure we're working with datetime objects
        created_time = self.created_at
        return timezone.now() > created_time + timedelta(minutes=10)

    def increment_attempts(self):
        """Increment failed attempts"""
        current_attempts = getattr(self, 'attempts', 0)
        self.attempts = current_attempts + 1
        self.save(update_fields=['attempts'])

    def is_max_attempts_reached(self):
        """Check if max attempts reached"""
        return self.attempts >= self.max_attempts


# --------------------
# Media (Images / Videos) with admin approval workflow
# --------------------
class MediaAsset(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
    
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    turf = models.ForeignKey(Turf, on_delete=models.CASCADE, related_name="media")
    unit = models.ForeignKey(TurfUnit, on_delete=models.SET_NULL, null=True, blank=True, related_name="media", help_text="Specific court/unit this image belongs to")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="uploads")
    file = models.FileField(upload_to="turfs/media/")
    caption = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.turf.name} - {self.caption or self.file.name}"

    # Helpers used in templates
    @property
    def is_image(self):
        name = (self.file.name or "").lower()
        return name.endswith((".jpg", ".jpeg", ".png", ".webp", ".gif"))

    @property
    def is_video(self):
        name = (self.file.name or "").lower()
        return name.endswith((".mp4", ".webm", ".mov", ".m4v"))

    def delete(self, *args, **kwargs):
        """
        Override delete method to ensure file is completely removed from filesystem
        """
        import os
        from django.conf import settings
        
        # Get the file path before deletion
        if self.file:
            file_path = self.file.path
            # Delete the model instance first
            super().delete(*args, **kwargs)
            # Then delete the file from filesystem
            try:
                if os.path.isfile(file_path):
                    os.remove(file_path)
            except (OSError, ValueError):
                # File might already be deleted or path might be invalid
                pass
        else:
            # No file associated, just delete the model
            super().delete(*args, **kwargs)


class Advertisement(models.Model):
    """Advertisement/Promotion popup model"""
    title = models.CharField(max_length=200, help_text="Title of the advertisement")
    image = models.ImageField(upload_to='advertisements/', help_text="Square image for the popup (recommended: 400x400px)")
    promo_code = models.CharField(max_length=50, blank=True, help_text="Promo code if applicable")
    description = models.TextField(blank=True, help_text="Description of the offer")
    is_active = models.BooleanField(default=False, help_text="Only active advertisements will be shown")
    start_date = models.DateTimeField(auto_now_add=True, help_text="When this advertisement was created")
    end_date = models.DateTimeField(blank=True, null=True, help_text="Optional end date for the advertisement")
    
    class Meta:
        ordering = ['-start_date']
        verbose_name = "Advertisement"
        verbose_name_plural = "Advertisements"
    
    def __str__(self):
        return f"{self.title} ({'Active' if self.is_active else 'Inactive'})"
    
    @property
    def is_currently_active(self):
        """Check if advertisement is currently active and within date range"""
        if not self.is_active:
            return False
        if self.end_date and timezone.now() > self.end_date:
            return False
        return True


class ContactQuery(models.Model):
    """Contact/Support queries submitted via the public site.
    Kept simple and indexed for admin review.
    """
    STATUS_NEW = 'new'
    STATUS_VIEWED = 'viewed'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = [
        (STATUS_NEW, 'New'),
        (STATUS_VIEWED, 'Viewed'),
        (STATUS_CLOSED, 'Closed'),
    ]

    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_NEW)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['email']),
        ]

    def __str__(self):
        return f"{self.subject} - {self.email} ({self.status})"

class PendingPayment(models.Model):
    """Model to track pending payments with timer functionality"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pending_payments')
    turf = models.ForeignKey(Turf, on_delete=models.CASCADE)
    unit = models.ForeignKey(TurfUnit, on_delete=models.CASCADE)
    selected_slots = models.JSONField()  # Store slot IDs and details
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()  # When the payment expires
    is_active = models.BooleanField(default=True, help_text="Whether this pending payment is still valid")
    
    class Meta:
        db_table = 'pending_payments'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Pending Payment - {self.user.username} - {self.turf.name} - {self.unit.name}"
    
    @property
    def time_remaining(self):
        """Calculate time remaining in seconds"""
        now = timezone.now()
        expires_time = self.expires_at
        if now >= expires_time:
            return 0
        return int((expires_time - now).total_seconds())
    
    @property
    def is_expired(self):
        """Check if payment has expired"""
        return timezone.now() >= self.expires_at
    
    def get_slot_ids(self):
        """Get list of slot IDs from selected slots"""
        return [slot_data['slot_id'] for slot_data in self.selected_slots]
    
    def mark_as_expired(self):
        """Mark this pending payment as expired"""
        self.is_active = False
        self.save()


class AdvancePaymentPercentage(models.Model):
    """Model to store advance payment percentage for each turf"""
    turf = models.OneToOneField(Turf, on_delete=models.CASCADE, related_name='advance_payment_settings')
    percentage = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Advance payment percentage (0-100)"
    )
    is_active = models.BooleanField(default=True, help_text="Whether this advance payment setting is active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_advance_payments')
    
    class Meta:
        verbose_name = "Advance Payment Percentage"
        verbose_name_plural = "Advance Payment Percentages"
        ordering = ['turf__name']
    
    def __str__(self):
        return f"{self.turf.name} - {self.percentage}%"
    
    def get_advance_amount(self, total_amount):
        """Calculate advance amount based on percentage"""
        return (total_amount * self.percentage) / 100


# --------------------
# OTP Verification for Password Reset
# --------------------
class PasswordResetOTP(models.Model):
    email = models.EmailField()
    otp_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=False, help_text="Whether this OTP has been verified")
    expires_at = models.DateTimeField()
    
    class Meta:
        verbose_name = "Password Reset OTP"
        verbose_name_plural = "Password Reset OTPs"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"OTP for {self.email} - {self.otp_code}"
    
    @classmethod
    def generate_otp(cls, email):
        """Generate a new OTP for the given email"""
        # Delete any existing OTPs for this email
        cls.objects.filter(email=email).delete()
        
        # Generate 6-digit OTP
        otp_code = ''.join(random.choices(string.digits, k=6))
        
        # Create new OTP (expires in 10 minutes)
        expires_at = timezone.now() + timedelta(minutes=10)
        
        return cls.objects.create(
            email=email,
            otp_code=otp_code,
            expires_at=expires_at
        )
    
    def is_valid(self):
        """Check if OTP is still valid (not expired and not verified)"""
        return not self.is_verified and timezone.now() < self.expires_at
    
    def verify(self):
        """Mark OTP as verified"""
        self.is_verified = True
        self.save()


# --------------------
# Customer Support System
# --------------------
class CustomerSupport(models.Model):
    """Model to store customer support inquiries and feedback"""
    
    STATUS_NEW = "new"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_RESOLVED = "resolved"
    STATUS_CLOSED = "closed"
    
    STATUS_CHOICES = [
        (STATUS_NEW, "New"),
        (STATUS_IN_PROGRESS, "In Progress"),
        (STATUS_RESOLVED, "Resolved"),
        (STATUS_CLOSED, "Closed"),
    ]
    
    PRIORITY_LOW = "low"
    PRIORITY_MEDIUM = "medium"
    PRIORITY_HIGH = "high"
    PRIORITY_URGENT = "urgent"
    
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, "Low"),
        (PRIORITY_MEDIUM, "Medium"),
        (PRIORITY_HIGH, "High"),
        (PRIORITY_URGENT, "Urgent"),
    ]
    
    CATEGORY_GENERAL = "general"
    CATEGORY_BOOKING = "booking"
    CATEGORY_PAYMENT = "payment"
    CATEGORY_TECHNICAL = "technical"
    CATEGORY_REFUND = "refund"
    CATEGORY_COMPLAINT = "complaint"
    CATEGORY_SUGGESTION = "suggestion"
    
    CATEGORY_CHOICES = [
        (CATEGORY_GENERAL, "General Inquiry"),
        (CATEGORY_BOOKING, "Booking Related"),
        (CATEGORY_PAYMENT, "Payment Issue"),
        (CATEGORY_TECHNICAL, "Technical Support"),
        (CATEGORY_REFUND, "Refund Request"),
        (CATEGORY_COMPLAINT, "Complaint"),
        (CATEGORY_SUGGESTION, "Suggestion"),
    ]
    
    # Basic Information
    name = models.CharField(max_length=100, help_text="Customer's full name")
    email = models.EmailField(help_text="Customer's email address")
    phone = models.CharField(max_length=15, blank=True, null=True, help_text="Customer's phone number")
    
    # Inquiry Details
    subject = models.CharField(max_length=200, help_text="Brief subject of the inquiry")
    message = models.TextField(help_text="Detailed message from customer")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=CATEGORY_GENERAL)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default=PRIORITY_MEDIUM)
    
    # Status and Management
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                   related_name='assigned_support_tickets', 
                                   help_text="Admin user assigned to handle this ticket")
    
    # Response and Resolution
    admin_response = models.TextField(blank=True, null=True, help_text="Admin's response to the customer")
    resolution_notes = models.TextField(blank=True, null=True, help_text="Internal notes about resolution")
    
    # Additional Information
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                           related_name='support_tickets', help_text="Registered user (if applicable)")
    booking = models.ForeignKey('Booking', on_delete=models.SET_NULL, null=True, blank=True, 
                              related_name='support_tickets', help_text="Related booking (if applicable)")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    ip_address = models.GenericIPAddressField(null=True, blank=True, help_text="Customer's IP address")
    user_agent = models.TextField(blank=True, null=True, help_text="Customer's browser information")
    
    class Meta:
        verbose_name = "Customer Support Ticket"
        verbose_name_plural = "Customer Support Tickets"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'priority']),
            models.Index(fields=['category', 'created_at']),
            models.Index(fields=['assigned_to', 'status']),
        ]
    
    def __str__(self):
        return f"#{self.id} - {self.subject} ({self.get_status_display()})"
    
    def get_priority_color(self):
        """Get Bootstrap color class for priority"""
        colors = {
            self.PRIORITY_LOW: 'success',
            self.PRIORITY_MEDIUM: 'info',
            self.PRIORITY_HIGH: 'warning',
            self.PRIORITY_URGENT: 'danger',
        }
        return colors.get(str(self.priority), 'info')
    
    def get_status_color(self):
        """Get Bootstrap color class for status"""
        colors = {
            self.STATUS_NEW: 'primary',
            self.STATUS_IN_PROGRESS: 'warning',
            self.STATUS_RESOLVED: 'success',
            self.STATUS_CLOSED: 'secondary',
        }
        return colors.get(str(self.status), 'primary')
    
    def mark_resolved(self, admin_user=None, resolution_notes=None):
        """Mark ticket as resolved"""
        self.status = self.STATUS_RESOLVED
        self.resolved_at = timezone.now()
        if admin_user:
            self.assigned_to = admin_user
        if resolution_notes:
            self.resolution_notes = resolution_notes
        self.save()
    
    def assign_to(self, admin_user):
        """Assign ticket to admin user"""
        self.assigned_to = admin_user
        if self.status == self.STATUS_NEW:
            self.status = self.STATUS_IN_PROGRESS
        self.save()
    
    @property
    def is_new(self):
        return self.status == self.STATUS_NEW
    
    @property
    def is_resolved(self):
        return self.status in [self.STATUS_RESOLVED, self.STATUS_CLOSED]
    
    @property
    def days_since_created(self):
        """Get number of days since ticket was created"""
        created_time = self.created_at
        return (timezone.now() - created_time).days


# --------------------
# Turf Review System
# --------------------
class TurfReview(models.Model):
    """Model for user reviews and ratings of turfs"""
    
    RATING_CHOICES = [
        (1, '1 Star - Poor'),
        (2, '2 Stars - Fair'),
        (3, '3 Stars - Good'),
        (4, '4 Stars - Very Good'),
        (5, '5 Stars - Excellent'),
    ]
    
    # Basic review information
    turf = models.ForeignKey(Turf, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='turf_reviews')
    booking = models.ForeignKey('Booking', on_delete=models.SET_NULL, null=True, blank=True, 
                               related_name='review', help_text="Related booking (if review is from a booking)")
    
    # Review content
    rating = models.PositiveIntegerField(choices=RATING_CHOICES, help_text="Rating from 1 to 5 stars")
    comment = models.TextField(help_text="Detailed review comment")
    
    # Additional rating categories (optional)
    facility_rating = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True, 
                                                 help_text="Facility quality rating")
    cleanliness_rating = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True, 
                                                    help_text="Cleanliness rating")
    staff_rating = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True, 
                                              help_text="Staff service rating")
    value_rating = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True, 
                                              help_text="Value for money rating")
    
    # Review status and moderation
    is_verified = models.BooleanField(default=False, help_text="Whether this review is verified (from actual booking)")
    is_approved = models.BooleanField(default=True, help_text="Whether this review is approved for display")
    is_featured = models.BooleanField(default=False, help_text="Whether this review is featured")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Helpful votes
    helpful_votes = models.PositiveIntegerField(default=0, help_text="Number of helpful votes")
    
    class Meta:
        verbose_name = "Turf Review"
        verbose_name_plural = "Turf Reviews"
        ordering = ['-created_at']
        unique_together = ['turf', 'user']  # One review per user per turf
        indexes = [
            models.Index(fields=['turf', 'rating']),
            models.Index(fields=['turf', 'is_approved']),
            models.Index(fields=['user', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.turf.name} - {self.user.username} ({self.rating} stars)"
    
    @property
    def overall_rating_display(self):
        """Get display text for overall rating"""
        return dict(self.RATING_CHOICES).get(self.rating, 'Unknown')
    
    @property
    def is_recent(self):
        """Check if review is recent (within 30 days)"""
        return (timezone.now() - self.created_at).days <= 30
    
    @property
    def has_detailed_ratings(self):
        """Check if review has detailed category ratings"""
        return any([self.facility_rating, self.cleanliness_rating, self.staff_rating, self.value_rating])
    
    def get_average_detailed_rating(self):
        """Get average of detailed ratings if available"""
        ratings = [r for r in [self.facility_rating, self.cleanliness_rating, 
                              self.staff_rating, self.value_rating] if r is not None]
        if ratings:
            return sum(ratings) / len(ratings)
        return None
    
    def mark_as_verified(self):
        """Mark review as verified (from actual booking)"""
        self.is_verified = True
        self.save(update_fields=['is_verified'])
    
    def increment_helpful_votes(self):
        """Increment helpful votes count"""
        self.helpful_votes += 1
        self.save(update_fields=['helpful_votes'])


class ReviewHelpfulVote(models.Model):
    """Model to track helpful votes on reviews"""
    review = models.ForeignKey(TurfReview, on_delete=models.CASCADE, related_name='helpful_vote_records')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='review_votes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['review', 'user']  # One vote per user per review
        verbose_name = "Review Helpful Vote"
        verbose_name_plural = "Review Helpful Votes"
    
    def __str__(self):
        return f"{self.user.username} voted helpful on {self.review}"
