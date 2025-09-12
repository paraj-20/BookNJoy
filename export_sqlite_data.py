#!/usr/bin/env python
"""
Export all data from SQLite database
This script will extract all data from your local db.sqlite3
"""

import os
import sys
import django
import sqlite3
import json
from pathlib import Path

# Add the project root to Python path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Set Django settings to use SQLite
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth import get_user_model
from booking.models import *
from tournaments.models import *
from promotions.models import *
from location_services.models import *

def export_all_data():
    """Export all data from SQLite database"""
    print("📊 Exporting all data from SQLite database...")
    
    # Export Users
    users_data = []
    for user in get_user_model().objects.all():
        users_data.append({
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'is_staff': user.is_staff,
            'is_superuser': user.is_superuser,
            'date_joined': user.date_joined.isoformat(),
            'is_active': user.is_active
        })
    
    # Export Turfs
    turfs_data = []
    for turf in Turf.objects.all():
        turfs_data.append({
            'name': turf.name,
            'description': turf.description,
            'location': turf.location,
            'price_per_hour': float(turf.price_per_hour),
            'capacity': turf.capacity,
            'facilities': turf.facilities,
            'owner_username': turf.owner.username if turf.owner else None
        })
    
    # Export TurfUnits
    units_data = []
    for unit in TurfUnit.objects.all():
        units_data.append({
            'name': unit.name,
            'description': unit.description,
            'price_per_hour': float(unit.price_per_hour),
            'is_available': unit.is_available,
            'turf_name': unit.turf.name if unit.turf else None
        })
    
    # Export Bookings
    bookings_data = []
    for booking in Booking.objects.all():
        bookings_data.append({
            'user_username': booking.user.username if booking.user else None,
            'turf_name': booking.turf.name if booking.turf else None,
            'start_time': booking.start_time.isoformat() if booking.start_time else None,
            'end_time': booking.end_time.isoformat() if booking.end_time else None,
            'total_price': float(booking.total_price) if booking.total_price else 0,
            'status': booking.status
        })
    
    # Export Tournaments
    tournaments_data = []
    for tournament in Tournament.objects.all():
        tournaments_data.append({
            'name': tournament.name,
            'description': tournament.description,
            'start_date': tournament.start_date.isoformat() if tournament.start_date else None,
            'end_date': tournament.end_date.isoformat() if tournament.end_date else None,
            'entry_fee': float(tournament.entry_fee) if tournament.entry_fee else 0,
            'max_teams': tournament.max_teams,
            'organizer_username': tournament.organizer.username if tournament.organizer else None
        })
    
    # Export PromoCodes
    promos_data = []
    for promo in PromoCode.objects.all():
        promos_data.append({
            'code': promo.code,
            'description': promo.description,
            'discount_type': promo.discount_type,
            'discount_value': float(promo.discount_value) if promo.discount_value else 0,
            'max_uses': promo.max_uses,
            'is_active': promo.is_active
        })
    
    # Save all data to JSON file
    all_data = {
        'users': users_data,
        'turfs': turfs_data,
        'units': units_data,
        'bookings': bookings_data,
        'tournaments': tournaments_data,
        'promos': promos_data
    }
    
    with open('exported_data.json', 'w') as f:
        json.dump(all_data, f, indent=2)
    
    print(f"✅ Exported {len(users_data)} users")
    print(f"✅ Exported {len(turfs_data)} turfs")
    print(f"✅ Exported {len(units_data)} units")
    print(f"✅ Exported {len(bookings_data)} bookings")
    print(f"✅ Exported {len(tournaments_data)} tournaments")
    print(f"✅ Exported {len(promos_data)} promo codes")
    print("✅ All data exported to exported_data.json")

if __name__ == '__main__':
    export_all_data()
