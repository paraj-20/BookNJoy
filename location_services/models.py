from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class UserLocation(models.Model):
    """Store user's current location for distance-based filtering"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='location')
    city = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    address = models.TextField(blank=True)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['city']),
            models.Index(fields=['latitude', 'longitude']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.city or 'Unknown location'}"

class City(models.Model):
    """Store city information for better organization"""
    name = models.CharField(max_length=100, unique=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default='India')
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name_plural = "Cities"
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['state']),
        ]
    
    def __str__(self):
        return f"{self.name}, {self.state}" if self.state else self.name

class DistancePreference(models.Model):
    """User's preferred search radius for turf discovery"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='distance_preference')
    max_distance_km = models.PositiveIntegerField(
        default=50,
        validators=[MinValueValidator(1), MaxValueValidator(500)],
        help_text="Maximum distance in kilometers to search for turfs"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.max_distance_km}km radius"
