from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.models import User
import json
from .utils import location_service, update_user_location
from .models import UserLocation, DistancePreference

@csrf_exempt
@require_http_methods(["POST"])
def update_user_location_view(request):
    """Update user's current location"""
    try:
        data = json.loads(request.body)
        lat = data.get('latitude')
        lon = data.get('longitude')
        city = data.get('city')
        address = data.get('address')
        
        if not lat or not lon:
            return JsonResponse({'error': 'Latitude and longitude are required'}, status=400)
        
        if request.user.is_authenticated:
            user_loc = update_user_location(request.user, lat, lon, city, address)
            return JsonResponse({
                'success': True,
                'message': 'Location updated successfully',
                'location': {
                    'latitude': user_loc.latitude,
                    'longitude': user_loc.longitude,
                    'city': user_loc.city,
                    'address': user_loc.address
                }
            })
        else:
            return JsonResponse({'error': 'User not authenticated'}, status=401)
            
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def user_location_view(request):
    """Get user's current location"""
    try:
        user_loc = UserLocation.objects.get(user=request.user)
        return JsonResponse({
            'latitude': user_loc.latitude,
            'longitude': user_loc.longitude,
            'city': user_loc.city,
            'address': user_loc.address,
            'last_updated': user_loc.last_updated.isoformat()
        })
    except UserLocation.DoesNotExist:
        return JsonResponse({'error': 'Location not found'}, status=404)

@login_required
def nearby_turfs_view(request):
    """Get turfs near user's location"""
    try:
        user_loc = UserLocation.objects.get(user=request.user)
        
        if not user_loc.latitude or not user_loc.longitude:
            return JsonResponse({'error': 'User location not available'}, status=400)
        
        max_distance = request.GET.get('max_distance', 50)
        try:
            max_distance = float(max_distance)
        except ValueError:
            max_distance = 50.0
        
        nearby_turfs = location_service.get_nearby_turfs(
            float(user_loc.latitude),
            float(user_loc.longitude),
            max_distance
        )
        
        turfs_data = []
        for turf in nearby_turfs:
            turfs_data.append({
                'id': turf.id,
                'name': turf.name,
                'city': turf.city,
                'location': turf.location,
                'distance': turf.distance_from_user,
                'price_per_hour': str(turf.default_price_per_hour),
                'main_image': turf.main_image.url if turf.main_image else None,
                'categories': [cat.name for cat in turf.categories.all()]
            })
        
        return JsonResponse({
            'success': True,
            'turfs': turfs_data,
            'user_location': {
                'latitude': user_loc.latitude,
                'longitude': user_loc.longitude,
                'city': user_loc.city
            },
            'max_distance': max_distance
        })
        
    except UserLocation.DoesNotExist:
        return JsonResponse({'error': 'User location not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def cities_list_view(request):
    """Get list of cities with turfs"""
    try:
        cities = location_service.get_cities_with_turfs()
        return JsonResponse({
            'success': True,
            'cities': cities
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def update_distance_preference_view(request):
    """Update user's preferred search radius"""
    if request.method == 'POST':
        try:
            max_distance = request.POST.get('max_distance')
            if max_distance:
                max_distance = int(max_distance)
                if 1 <= max_distance <= 500:
                    pref, created = DistancePreference.objects.get_or_create(user=request.user)
                    pref.max_distance_km = max_distance
                    pref.save()
                    
                    return JsonResponse({
                        'success': True,
                        'message': 'Distance preference updated',
                        'max_distance_km': pref.max_distance_km
                    })
                else:
                    return JsonResponse({'error': 'Distance must be between 1 and 500 km'}, status=400)
            else:
                return JsonResponse({'error': 'Max distance is required'}, status=400)
        except ValueError:
            return JsonResponse({'error': 'Invalid distance value'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'POST method required'}, status=405)

@login_required
def get_distance_preference_view(request):
    """Get user's distance preference"""
    try:
        pref = DistancePreference.objects.get(user=request.user)
        return JsonResponse({
            'max_distance_km': pref.max_distance_km
        })
    except DistancePreference.DoesNotExist:
        return JsonResponse({
            'max_distance_km': 50  # Default value
        })
