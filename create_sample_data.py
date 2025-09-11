#!/usr/bin/env python
"""
Create sample data for the cricket booking website
This will populate the database with initial data
"""

import os
import sys
import django
from pathlib import Path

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

def create_sample_data():
    """Create sample data for the website"""
    print("Creating sample data...")
    
    User = get_user_model()
    
    # Create sample users
    if not User.objects.filter(username='admin').exists():
        admin = User.objects.create_superuser(
            username='admin',
            email='admin@booknjoy.com',
            password='admin123'
        )
        print("Admin user created")
    else:
        admin = User.objects.get(username='admin')
    
    # Create sample turf
    if not Turf.objects.exists():
        turf = Turf.objects.create(
            name='Cricket Ground 1',
            description='Premium cricket ground with excellent facilities',
            location='Mumbai, Maharashtra',
            price_per_hour=500,
            capacity=22,
            facilities='Parking, Changing Room, Water, Refreshments',
            owner=admin
        )
        print("Sample turf created")
        
        # Create sample units
        unit1 = TurfUnit.objects.create(
            turf=turf,
            name='Main Ground',
            description='Main cricket ground',
            price_per_hour=500,
            is_available=True
        )
        
        unit2 = TurfUnit.objects.create(
            turf=turf,
            name='Practice Net',
            description='Practice net for batting',
            price_per_hour=200,
            is_available=True
        )
        print("Sample units created")
    
    # Create sample tournament
    if not Tournament.objects.exists():
        tournament = Tournament.objects.create(
            name='Summer Cricket Championship',
            description='Annual cricket tournament',
            start_date='2024-12-01',
            end_date='2024-12-31',
            entry_fee=1000,
            max_teams=16,
            organizer=admin
        )
        print("Sample tournament created")
    
    # Create sample promo code
    if not PromoCode.objects.exists():
        promo = PromoCode.objects.create(
            code='WELCOME20',
            description='Welcome discount',
            discount_type='percentage',
            discount_value=20,
            max_uses=100,
            is_active=True
        )
        print("Sample promo code created")
    
    print("Sample data creation completed!")

if __name__ == '__main__':
    create_sample_data()
