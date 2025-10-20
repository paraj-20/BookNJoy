import requests
import json
from typing import Optional, Tuple, Dict, Any
from django.conf import settings
from geopy.distance import geodesic
from geopy.geocoders import Nominatim
import logging

logger = logging.getLogger(__name__)

class LocationService:
    """Service class for handling location-related operations"""
    
    def __init__(self):
        self.google_api_key = getattr(settings, 'GOOGLE_MAPS_API_KEY', '')
        self.geocoder = Nominatim(user_agent="cricket_booking_app")
    
    def geocode_address(self, address: str) -> Optional[Dict[str, Any]]:
        """
        Geocode an address using Nominatim (free service)
        Returns dict with lat, lon, city, state, country
        """
        try:
            location = self.geocoder.geocode(address)
            if location:
                # Extract address components
                address_parts = location.raw.get('address', {})
                
                return {
                    'latitude': location.latitude,
                    'longitude': location.longitude,
                    'city': address_parts.get('city') or address_parts.get('town') or address_parts.get('village'),
                    'state': address_parts.get('state'),
                    'country': address_parts.get('country'),
                    'full_address': location.address,
                    'raw': location.raw
                }
        except Exception as e:
            logger.error(f"Geocoding error for address '{address}': {e}")
        
        return None
    
    def reverse_geocode(self, lat: float, lon: float) -> Optional[Dict[str, Any]]:
        """
        Reverse geocode coordinates to get address
        """
        try:
            location = self.geocoder.reverse(f"{lat}, {lon}")
            if location:
                address_parts = location.raw.get('address', {})
                
                return {
                    'city': address_parts.get('city') or address_parts.get('town') or address_parts.get('village'),
                    'state': address_parts.get('state'),
                    'country': address_parts.get('country'),
                    'full_address': location.address,
                    'raw': location.raw
                }
        except Exception as e:
            logger.error(f"Reverse geocoding error for coordinates ({lat}, {lon}): {e}")
        
        return None
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate distance between two coordinates in kilometers
        """
        try:
            coords1 = (lat1, lon1)
            coords2 = (lat2, lon2)
            distance = geodesic(coords1, coords2).kilometers
            return round(distance, 2)
        except Exception as e:
            logger.error(f"Distance calculation error: {e}")
            return 0.0
    
    def get_nearby_turfs(self, user_lat: float, user_lon: float, max_distance: float = 50.0):
        """
        Get turfs within specified distance from user location
        """
        from booking.models import Turf
        
        nearby_turfs = []
        turfs = Turf.objects.filter(
            latitude__isnull=False,
            longitude__isnull=False
        )
        
        for turf in turfs:
            distance = self.calculate_distance(
                user_lat, user_lon,
                float(turf.latitude), float(turf.longitude)
            )
            
            if distance <= max_distance:
                turf.distance_from_user = distance
                nearby_turfs.append(turf)
        
        # Sort by distance
        nearby_turfs.sort(key=lambda x: x.distance_from_user)
        return nearby_turfs
    
    def get_cities_with_turfs(self):
        """
        Get list of cities that have turfs
        """
        from booking.models import Turf
        
        cities = Turf.objects.exclude(
            city__isnull=True
        ).exclude(
            city__exact=''
        ).values_list('city', flat=True).distinct()
        
        return sorted(list(cities))
    
    def validate_coordinates(self, lat: float, lon: float) -> bool:
        """
        Validate if coordinates are within reasonable bounds
        """
        return -90 <= lat <= 90 and -180 <= lon <= 180

# Global instance
location_service = LocationService()

def get_user_location_from_browser(request) -> Optional[Dict[str, Any]]:
    """
    Extract user location from request (set by JavaScript)
    """
    try:
        lat = request.GET.get('lat')
        lon = request.GET.get('lon')
        
        if lat and lon:
            lat = float(lat)
            lon = float(lon)
            
            if location_service.validate_coordinates(lat, lon):
                return {
                    'latitude': lat,
                    'longitude': lon
                }
    except (ValueError, TypeError):
        pass
    
    return None

def update_user_location(user, lat: float, lon: float, city: str = None, address: str = None):
    """
    Update or create user location
    """
    from .models import UserLocation
    
    user_loc, created = UserLocation.objects.get_or_create(user=user)
    user_loc.latitude = lat
    user_loc.longitude = lon
    user_loc.city = city
    user_loc.address = address
    user_loc.save()
    
    return user_loc
