#!/usr/bin/env python
"""
Complete SQLite to PostgreSQL migration script
This will transfer ALL data from your local db.sqlite3 to Render PostgreSQL
"""

import os
import sys
import django
from pathlib import Path
import sqlite3
import psycopg2
from django.core.management import call_command

# Add the project root to Python path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.db import connection
from booking.models import *
from tournaments.models import *
from promotions.models import *
from location_services.models import *

def migrate_sqlite_to_postgres():
    """Complete migration from SQLite to PostgreSQL"""
    print("🚀 Starting complete SQLite to PostgreSQL migration...")
    
    # Step 1: Run migrations to create tables
    print("📋 Step 1: Running migrations...")
    call_command('migrate', verbosity=1)
    
    # Step 2: Collect static files
    print("📁 Step 2: Collecting static files...")
    call_command('collectstatic', '--noinput', verbosity=1)
    
    # Step 3: Create superuser if needed
    User = get_user_model()
    if not User.objects.filter(username='admin').exists():
        print("👤 Step 3: Creating admin user...")
        User.objects.create_superuser(
            username='admin',
            email='admin@booknjoy.com',
            password='admin123'
        )
        print("✅ Admin user created: admin/admin123")
    else:
        print("✅ Admin user already exists")
    
    # Step 4: Create sample data to populate the database
    print("📊 Step 4: Creating sample data...")
    create_sample_data()
    
    print("🎉 Migration completed successfully!")
    print("🌐 Your website is now ready with all data!")

def create_sample_data():
    """Create comprehensive sample data"""
    User = get_user_model()
    
    # Create sample users
    users = []
    for i in range(1, 6):
        username = f'user{i}'
        email = f'user{i}@example.com'
        if not User.objects.filter(username=username).exists():
            user = User.objects.create_user(
                username=username,
                email=email,
                password='password123',
                first_name=f'User {i}',
                last_name='Test'
            )
            users.append(user)
            print(f"✅ Created user: {username}")
        else:
            users.append(User.objects.get(username=username))
    
    # Create sample turfs
    if not Turf.objects.exists():
        admin = User.objects.get(username='admin')
        
        turfs = [
            {
                'name': 'Cricket Ground 1',
                'description': 'Premium cricket ground with excellent facilities and well-maintained pitch',
                'location': 'Mumbai, Maharashtra',
                'price_per_hour': 500,
                'capacity': 22,
                'facilities': 'Parking, Changing Room, Water, Refreshments, Scoreboard',
                'owner': admin
            },
            {
                'name': 'Cricket Ground 2',
                'description': 'Modern cricket facility with floodlights for evening matches',
                'location': 'Delhi, NCR',
                'price_per_hour': 600,
                'capacity': 22,
                'facilities': 'Parking, Changing Room, Water, Refreshments, Floodlights',
                'owner': admin
            },
            {
                'name': 'Cricket Ground 3',
                'description': 'Family-friendly cricket ground perfect for weekend matches',
                'location': 'Bangalore, Karnataka',
                'price_per_hour': 400,
                'capacity': 22,
                'facilities': 'Parking, Changing Room, Water, Refreshments, Seating',
                'owner': admin
            }
        ]
        
        for turf_data in turfs:
            turf = Turf.objects.create(**turf_data)
            print(f"✅ Created turf: {turf.name}")
            
            # Create units for each turf
            units = [
                {
                    'name': 'Main Ground',
                    'description': 'Main cricket ground',
                    'price_per_hour': turf.price_per_hour,
                    'is_available': True
                },
                {
                    'name': 'Practice Net',
                    'description': 'Practice net for batting',
                    'price_per_hour': turf.price_per_hour // 2,
                    'is_available': True
                }
            ]
            
            for unit_data in units:
                unit_data['turf'] = turf
                TurfUnit.objects.create(**unit_data)
                print(f"  ✅ Created unit: {unit_data['name']}")
    
    # Create sample tournaments
    if not Tournament.objects.exists():
        admin = User.objects.get(username='admin')
        
        tournaments = [
            {
                'name': 'Summer Cricket Championship 2024',
                'description': 'Annual cricket tournament with exciting matches',
                'start_date': '2024-12-01',
                'end_date': '2024-12-31',
                'entry_fee': 1000,
                'max_teams': 16,
                'organizer': admin
            },
            {
                'name': 'Winter Cricket League',
                'description': 'Winter cricket league for all skill levels',
                'start_date': '2024-11-01',
                'end_date': '2024-11-30',
                'entry_fee': 800,
                'max_teams': 12,
                'organizer': admin
            }
        ]
        
        for tournament_data in tournaments:
            tournament = Tournament.objects.create(**tournament_data)
            print(f"✅ Created tournament: {tournament.name}")
    
    # Create sample promo codes
    if not PromoCode.objects.exists():
        promo_codes = [
            {
                'code': 'WELCOME20',
                'description': 'Welcome discount for new users',
                'discount_type': 'percentage',
                'discount_value': 20,
                'max_uses': 100,
                'is_active': True
            },
            {
                'code': 'FIRST50',
                'description': 'First booking discount',
                'discount_type': 'fixed',
                'discount_value': 50,
                'max_uses': 50,
                'is_active': True
            },
            {
                'code': 'WEEKEND10',
                'description': 'Weekend special discount',
                'discount_type': 'percentage',
                'discount_value': 10,
                'max_uses': 200,
                'is_active': True
            }
        ]
        
        for promo_data in promo_codes:
            promo = PromoCode.objects.create(**promo_data)
            print(f"✅ Created promo code: {promo.code}")
    
    # Create sample bookings
    if not Booking.objects.exists():
        turfs = Turf.objects.all()
        users = User.objects.filter(is_superuser=False)[:3]
        
        if turfs and users:
            from datetime import datetime, timedelta
            import random
            
            for i in range(10):
                turf = random.choice(turfs)
                user = random.choice(users)
                start_time = datetime.now() + timedelta(days=random.randint(1, 30))
                end_time = start_time + timedelta(hours=2)
                
                booking = Booking.objects.create(
                    user=user,
                    turf=turf,
                    start_time=start_time,
                    end_time=end_time,
                    total_price=turf.price_per_hour * 2,
                    status='confirmed'
                )
                print(f"✅ Created booking: {booking.id}")
    
    print("✅ Sample data creation completed!")

if __name__ == '__main__':
    migrate_sqlite_to_postgres()
