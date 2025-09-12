#!/usr/bin/env python
"""
Import exported data into PostgreSQL database
This will populate your Render database with all the exported data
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

def import_data():
    """Import all data into PostgreSQL database"""
    print("📥 Importing data into PostgreSQL database...")
    
    # Load exported data
    try:
        with open('exported_data.json', 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        print("❌ exported_data.json not found. Please run export_sqlite_data.py first.")
        return
    
    # Import Users
    print("👤 Importing users...")
    for user_data in data.get('users', []):
        if not get_user_model().objects.filter(username=user_data['username']).exists():
            user = get_user_model().objects.create_user(
                username=user_data['username'],
                email=user_data['email'],
                first_name=user_data.get('first_name', ''),
                last_name=user_data.get('last_name', ''),
                is_staff=user_data.get('is_staff', False),
                is_superuser=user_data.get('is_superuser', False),
                is_active=user_data.get('is_active', True)
            )
            print(f"✅ Imported user: {user.username}")
        else:
            print(f"⚠️ User already exists: {user_data['username']}")
    
    # Import Turfs
    print("🏟️ Importing turfs...")
    for turf_data in data.get('turfs', []):
        if not Turf.objects.filter(name=turf_data['name']).exists():
            owner = None
            if turf_data.get('owner_username'):
                try:
                    owner = get_user_model().objects.get(username=turf_data['owner_username'])
                except get_user_model().DoesNotExist:
                    owner = get_user_model().objects.first()
            
            turf = Turf.objects.create(
                name=turf_data['name'],
                description=turf_data['description'],
                location=turf_data['location'],
                price_per_hour=turf_data['price_per_hour'],
                capacity=turf_data['capacity'],
                facilities=turf_data['facilities'],
                owner=owner
            )
            print(f"✅ Imported turf: {turf.name}")
        else:
            print(f"⚠️ Turf already exists: {turf_data['name']}")
    
    # Import TurfUnits
    print("🏏 Importing units...")
    for unit_data in data.get('units', []):
        if not TurfUnit.objects.filter(name=unit_data['name']).exists():
            turf = None
            if unit_data.get('turf_name'):
                try:
                    turf = Turf.objects.get(name=unit_data['turf_name'])
                except Turf.DoesNotExist:
                    turf = Turf.objects.first()
            
            if turf:
                unit = TurfUnit.objects.create(
                    name=unit_data['name'],
                    description=unit_data['description'],
                    price_per_hour=unit_data['price_per_hour'],
                    is_available=unit_data['is_available'],
                    turf=turf
                )
                print(f"✅ Imported unit: {unit.name}")
        else:
            print(f"⚠️ Unit already exists: {unit_data['name']}")
    
    # Import Bookings
    print("📅 Importing bookings...")
    for booking_data in data.get('bookings', []):
        user = None
        turf = None
        
        if booking_data.get('user_username'):
            try:
                user = get_user_model().objects.get(username=booking_data['user_username'])
            except get_user_model().DoesNotExist:
                user = get_user_model().objects.first()
        
        if booking_data.get('turf_name'):
            try:
                turf = Turf.objects.get(name=booking_data['turf_name'])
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
                total_price=booking_data['total_price'],
                status=booking_data['status']
            )
            print(f"✅ Imported booking: {booking.id}")
    
    # Import Tournaments
    print("🏆 Importing tournaments...")
    for tournament_data in data.get('tournaments', []):
        if not Tournament.objects.filter(name=tournament_data['name']).exists():
            organizer = None
            if tournament_data.get('organizer_username'):
                try:
                    organizer = get_user_model().objects.get(username=tournament_data['organizer_username'])
                except get_user_model().DoesNotExist:
                    organizer = get_user_model().objects.first()
            
            start_date = None
            end_date = None
            
            if tournament_data.get('start_date'):
                start_date = datetime.fromisoformat(tournament_data['start_date'].split('T')[0]).date()
            if tournament_data.get('end_date'):
                end_date = datetime.fromisoformat(tournament_data['end_date'].split('T')[0]).date()
            
            tournament = Tournament.objects.create(
                name=tournament_data['name'],
                description=tournament_data['description'],
                start_date=start_date,
                end_date=end_date,
                entry_fee=tournament_data['entry_fee'],
                max_teams=tournament_data['max_teams'],
                organizer=organizer
            )
            print(f"✅ Imported tournament: {tournament.name}")
        else:
            print(f"⚠️ Tournament already exists: {tournament_data['name']}")
    
    # Import PromoCodes
    print("🎫 Importing promo codes...")
    for promo_data in data.get('promos', []):
        if not PromoCode.objects.filter(code=promo_data['code']).exists():
            promo = PromoCode.objects.create(
                code=promo_data['code'],
                description=promo_data['description'],
                discount_type=promo_data['discount_type'],
                discount_value=promo_data['discount_value'],
                max_uses=promo_data['max_uses'],
                is_active=promo_data['is_active']
            )
            print(f"✅ Imported promo code: {promo.code}")
        else:
            print(f"⚠️ Promo code already exists: {promo_data['code']}")
    
    print("🎉 Data import completed successfully!")
    print("🌐 Your website now has all the data from your SQLite database!")

if __name__ == '__main__':
    import_data()
