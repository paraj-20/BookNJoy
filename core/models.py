from django.db import models
from django.conf import settings


class Turf(models.Model):
    """
    Turf model - Represents a turf facility owned by an owner.
    Each owner can have multiple turfs.
    """
    owner = models.ForeignKey(
        'owners.Owner',
        on_delete=models.CASCADE,
        related_name='turfs',
        db_index=True
    )
    name = models.CharField(max_length=200, db_index=True)
    description = models.TextField(blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    zip_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, default='India')
    google_map_link = models.URLField(blank=True, null=True)
    photo = models.ImageField(upload_to='turfs/photos/', blank=True, null=True)
    
    # Status
    is_active = models.BooleanField(default=True, db_index=True)
    is_default = models.BooleanField(default=False, db_index=True)  # First turf from owner form is default
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'core_turf'
        verbose_name = 'Turf'
        verbose_name_plural = 'Turfs'
        indexes = [
            models.Index(fields=['owner', 'is_active'], name='turf_owner_active_idx'),
            models.Index(fields=['name'], name='turf_name_idx'),
            models.Index(fields=['created_at'], name='turf_created_idx'),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.owner.business_name}"


class Unit(models.Model):
    """
    Unit model - Represents a unit within a turf (e.g., Unit 1, Unit 2).
    Each turf can have multiple units.
    Each owner should have at least one default unit when approved.
    """
    turf = models.ForeignKey(
        Turf,
        on_delete=models.CASCADE,
        related_name='units',
        db_index=True
    )
    name = models.CharField(max_length=100, db_index=True)
    description = models.TextField(blank=True)
    
    # Status
    is_active = models.BooleanField(default=True, db_index=True)
    is_default = models.BooleanField(default=False, db_index=True)  # Mark default unit
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'core_unit'
        verbose_name = 'Unit'
        verbose_name_plural = 'Units'
        indexes = [
            models.Index(fields=['turf', 'is_active'], name='unit_turf_active_idx'),
            models.Index(fields=['is_default'], name='unit_default_idx'),
            models.Index(fields=['created_at'], name='unit_created_idx'),
        ]
        # Ensure only one default unit per turf
        constraints = [
            models.UniqueConstraint(
                fields=['turf', 'is_default'],
                condition=models.Q(is_default=True),
                name='unique_default_unit_per_turf'
            )
        ]
    
    def __str__(self):
        return f"{self.name} - {self.turf.name}"


class Slot(models.Model):
    """
    Slot model - Represents a time slot for booking in a turf unit.
    Each slot belongs to a turf and optionally a unit.
    """
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('booked', 'Booked'),
        ('blocked', 'Blocked'),
    ]
    
    PRICING_MODE_CHOICES = [
        ('auto', 'Auto Pricing'),
        ('my', 'My Pricing'),
    ]
    
    owner = models.ForeignKey(
        'owners.Owner',
        on_delete=models.CASCADE,
        related_name='slots',
        db_index=True
    )
    turf = models.ForeignKey(
        Turf,
        on_delete=models.CASCADE,
        related_name='slots',
        db_index=True
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name='slots',
        null=True,
        blank=True,
        db_index=True
    )
    
    # Date and time
    date = models.DateField(db_index=True)
    start_time = models.TimeField(db_index=True)
    duration = models.FloatField(help_text="Duration in hours")
    
    # Pricing
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    pricing_mode = models.CharField(
        max_length=10,
        choices=PRICING_MODE_CHOICES,
        default='auto'
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='available',
        db_index=True
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'core_slot'
        verbose_name = 'Slot'
        verbose_name_plural = 'Slots'
        indexes = [
            models.Index(fields=['owner', 'date'], name='slot_owner_date_idx'),
            models.Index(fields=['turf', 'date'], name='slot_turf_date_idx'),
            models.Index(fields=['date', 'start_time'], name='slot_datetime_idx'),
            models.Index(fields=['status'], name='slot_status_idx'),
        ]
        ordering = ['date', 'start_time']
    
    def __str__(self):
        unit_name = self.unit.name if self.unit else 'All Units'
        return f"{self.turf.name} - {unit_name} - {self.date} {self.start_time}"
