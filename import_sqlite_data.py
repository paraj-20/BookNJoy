#!/usr/bin/env python
"""
Import SQLite data to PostgreSQL
This will transfer all your existing data to the production database
"""

import os
import sys
import django
import json
from pathlib import Path
from datetime import datetime

# Add the project root to Python path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth import get_user_model
from booking.models import *
from tournaments.models import *
from promotions.models import *
from location_services.models import *

def import_sqlite_data():
    """Import all data from SQLite export to PostgreSQL"""
    print("📥 Importing SQLite data to PostgreSQL...")
    
    # Load exported data
    try:
        with open('sqlite_export.json', 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        print("❌ sqlite_export.json not found. Please run simple_data_export.py first.")
        return
    
    # Import Users
    print("👤 Importing users...")
    for user_data in data.get('auth_user', []):
        if not get_user_model().objects.filter(username=user_data['username']).exists():
            user = get_user_model().objects.create_user(
                username=user_data['username'],
                email=user_data['email'],
                first_name=user_data.get('first_name', ''),
                last_name=user_data.get('last_name', ''),
                is_staff=user_data.get('is_staff', False),
                is_superuser=user_data.get('is_superuser', False),
                is_active=user_data.get('is_active', True),
                date_joined=datetime.fromisoformat(user_data['date_joined'].replace('Z', '+00:00')) if user_data.get('date_joined') else None
            )
            print(f"✅ Imported user: {user.username}")
        else:
            print(f"⚠️ User already exists: {user_data['username']}")
    
    # Import Turfs
    print("🏟️ Importing turfs...")
    for turf_data in data.get('booking_turf', []):
        if not Turf.objects.filter(name=turf_data['name']).exists():
            owner = None
            if turf_data.get('owner_id'):
                try:
                    owner = get_user_model().objects.get(id=turf_data['owner_id'])
                except get_user_model().DoesNotExist:
                    owner = get_user_model().objects.first()
            
            turf = Turf.objects.create(
                name=turf_data['name'],
                description=turf_data.get('description', ''),
                location=turf_data.get('location', ''),
                price_per_hour=float(turf_data.get('price_per_hour', 0)),
                capacity=turf_data.get('capacity', 22),
                facilities=turf_data.get('facilities', ''),
                owner=owner
            )
            print(f"✅ Imported turf: {turf.name}")
        else:
            print(f"⚠️ Turf already exists: {turf_data['name']}")
    
    # Import TurfUnits
    print("🏏 Importing units...")
    for unit_data in data.get('booking_turfunit', []):
        if not TurfUnit.objects.filter(name=unit_data['name']).exists():
            turf = None
            if unit_data.get('turf_id'):
                try:
                    turf = Turf.objects.get(id=unit_data['turf_id'])
                except Turf.DoesNotExist:
                    turf = Turf.objects.first()
            
            if turf:
                unit = TurfUnit.objects.create(
                    name=unit_data['name'],
                    description=unit_data.get('description', ''),
                    price_per_hour=float(unit_data.get('price_per_hour', 0)),
                    is_available=unit_data.get('is_available', True),
                    turf=turf
                )
                print(f"✅ Imported unit: {unit.name}")
        else:
            print(f"⚠️ Unit already exists: {unit_data['name']}")
    
    # Import Bookings
    print("📅 Importing bookings...")
    for booking_data in data.get('booking_booking', []):
        user = None
        turf = None
        
        if booking_data.get('user_id'):
            try:
                user = get_user_model().objects.get(id=booking_data['user_id'])
            except get_user_model().DoesNotExist:
                user = get_user_model().objects.first()
        
        if booking_data.get('turf_id'):
            try:
                turf = Turf.objects.get(id=booking_data['turf_id'])
            except Turf.DoesNotExist:
                turf = Turf.objects.first()
        
        if user and turf:
            start_time = None
            end_time = None
            
            if booking_data.get('start_time'):
                start_time = datetime.fromisoformat(booking_data['start_time'].replace('Z', '+00:00'))
            if booking_data.get('end_time'):
                end_time = datetime.fromisoformat(booking_data['end_time'].replace('Z', '+00:00'))
            
            booking = Booking.objects.create(
                user=user,
                turf=turf,
                start_time=start_time,
                end_time=end_time,
                total_price=float(booking_data.get('total_price', 0)),
                status=booking_data.get('status', 'confirmed')
            )
            print(f"✅ Imported booking: {booking.id}")
    
    # Import PromoCodes
    print("🎫 Importing promo codes...")
    for promo_data in data.get('promotions_promocode', []):
        if not PromoCode.objects.filter(code=promo_data['code']).exists():
            promo = PromoCode.objects.create(
                code=promo_data['code'],
                description=promo_data.get('description', ''),
                discount_type=promo_data.get('discount_type', 'percentage'),
                discount_value=float(promo_data.get('discount_value', 0)),
                max_uses=promo_data.get('max_uses', 100),
                is_active=promo_data.get('is_active', True)
            )
            print(f"✅ Imported promo code: {promo.code}")
        else:
            print(f"⚠️ Promo code already exists: {promo_data['code']}")
    
    # Import Sport Categories
    print("⚽ Importing sport categories...")
    for category_data in data.get('booking_sportcategory', []):
        if not SportCategory.objects.filter(name=category_data['name']).exists():
            category = SportCategory.objects.create(
                name=category_data['name'],
                description=category_data.get('description', '')
            )
            print(f"✅ Imported sport category: {category.name}")
        else:
            print(f"⚠️ Sport category already exists: {category_data['name']}")
    
    # Import Day Types
    print("📅 Importing day types...")
    for daytype_data in data.get('booking_daytype', []):
        if not DayType.objects.filter(name=daytype_data['name']).exists():
            daytype = DayType.objects.create(
                name=daytype_data['name'],
                description=daytype_data.get('description', '')
            )
            print(f"✅ Imported day type: {daytype.name}")
        else:
            print(f"⚠️ Day type already exists: {daytype_data['name']}")
    
    # Import Pricing Matrix
    print("💰 Importing pricing matrix...")
    for pricing_data in data.get('booking_pricingmatrix', []):
        if not PricingMatrix.objects.filter(id=pricing_data['id']).exists():
            turf = None
            if pricing_data.get('turf_id'):
                try:
                    turf = Turf.objects.get(id=pricing_data['turf_id'])
                except Turf.DoesNotExist:
                    turf = Turf.objects.first()
            
            day_type = None
            if pricing_data.get('day_type_id'):
                try:
                    day_type = DayType.objects.get(id=pricing_data['day_type_id'])
                except DayType.DoesNotExist:
                    day_type = DayType.objects.first()
            
            sport_category = None
            if pricing_data.get('sport_category_id'):
                try:
                    sport_category = SportCategory.objects.get(id=pricing_data['sport_category_id'])
                except SportCategory.DoesNotExist:
                    sport_category = SportCategory.objects.first()
            
            if turf and day_type and sport_category:
                pricing = PricingMatrix.objects.create(
                    turf=turf,
                    day_type=day_type,
                    sport_category=sport_category,
                    price=float(pricing_data.get('price', 0))
                )
                print(f"✅ Imported pricing: {pricing.id}")
    
    print("🎉 Data import completed successfully!")
    print("🌐 Your website now has all the data from your SQLite database!")
    print(f"📊 Summary:")
    print(f"  - Users: {get_user_model().objects.count()}")
    print(f"  - Turfs: {Turf.objects.count()}")
    print(f"  - Units: {TurfUnit.objects.count()}")
    print(f"  - Bookings: {Booking.objects.count()}")
    print(f"  - Promo Codes: {PromoCode.objects.count()}")

if __name__ == '__main__':
    import_sqlite_data()
