#!/usr/bin/env python
"""
Demo data creation script for TurfBook
Run this script to populate the database with sample data for testing
"""

import os
import sys
import django
from datetime import date, time, timedelta
from decimal import Decimal

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth.models import User
from booking.models import (
    Turf, TurfUnit, SportCategory, Session, DayType, 
    PricingMatrix, Slot, Profile
)

def create_demo_data():
    """Create demo data for testing"""
    print("Creating demo data...")
    
    # Create superuser if it doesn't exist
    if not User.objects.filter(username='admin').exists():
        admin_user = User.objects.create_user(
            username='admin',
            email='admin@turfbook.com',
            password='admin123',
            is_staff=True,
            is_superuser=True
        )
        Profile.objects.create(user=admin_user, role='admin')
        print(f"Created admin user: {admin_user.username}")
    
    # Create sport categories
    cricket_cat, _ = SportCategory.objects.get_or_create(
        name='Cricket',
        defaults={'slug': 'cricket', 'description': 'Cricket facilities'}
    )
    football_cat, _ = SportCategory.objects.get_or_create(
        name='Football',
        defaults={'slug': 'football', 'description': 'Football facilities'}
    )
    print(f"Created sport categories: {cricket_cat.name}, {football_cat.name}")
    
    # Create sessions
    morning_session, _ = Session.objects.get_or_create(
        name='morning',
        defaults={'start_time': '05:00', 'end_time': '12:00'}
    )
    afternoon_session, _ = Session.objects.get_or_create(
        name='afternoon',
        defaults={'start_time': '12:00', 'end_time': '17:00'}
    )
    evening_session, _ = Session.objects.get_or_create(
        name='evening',
        defaults={'start_time': '17:00', 'end_time': '21:00'}
    )
    print(f"Created sessions: {morning_session.name}, {afternoon_session.name}, {evening_session.name}")
    
    # Create day types
    weekday_type, _ = DayType.objects.get_or_create(
        name='weekday',
        defaults={'description': 'Monday to Friday'}
    )
    weekend_type, _ = DayType.objects.get_or_create(
        name='weekend',
        defaults={'description': 'Saturday and Sunday'}
    )
    print(f"Created day types: {weekday_type.name}, {weekend_type.name}")
    
    # Create demo turf
    demo_turf, _ = Turf.objects.get_or_create(
        name='Rajesh Cricket Ground',
        defaults={
            'location': 'Andheri West, Near Metro Station, Mumbai',
            'city': 'Mumbai',
            'default_price_per_hour': 1200.00,
            'description': 'Professional cricket facility with multiple playing units',
            'owner': User.objects.get(username='admin')
        }
    )
    demo_turf.categories.add(cricket_cat)
    print(f"Created turf: {demo_turf.name}")
    
    # Create demo units
    main_pitch, _ = TurfUnit.objects.get_or_create(
        turf=demo_turf,
        name='Main Pitch',
        defaults={
            'description': 'Professional cricket pitch with proper dimensions',
            'is_active': True,
            'order': 1
        }
    )
    
    practice_net_1, _ = TurfUnit.objects.get_or_create(
        turf=demo_turf,
        name='Practice Net 1',
        defaults={
            'description': 'Practice net with bowling machine',
            'is_active': True,
            'order': 2
        }
    )
    
    practice_net_2, _ = TurfUnit.objects.get_or_create(
        turf=demo_turf,
        name='Practice Net 2',
        defaults={
            'description': 'Practice net with manual bowling',
            'is_active': True,
            'order': 3
        }
    )
    print(f"Created units: {main_pitch.name}, {practice_net_1.name}, {practice_net_2.name}")
    
    # Create pricing matrix
    units = [main_pitch, practice_net_1, practice_net_2]
    sessions = [morning_session, afternoon_session, evening_session]
    day_types = [weekday_type, weekend_type]
    
    for unit in units:
        for session in sessions:
            for day_type in day_types:
                # Different pricing for different units and times
                if unit == main_pitch:
                    base_price = 1200 if day_type == weekend_type else 1000
                elif unit == practice_net_1:
                    base_price = 700 if day_type == weekend_type else 600
                else:  # practice_net_2
                    base_price = 600 if day_type == weekend_type else 500
                
                # Adjust for session
                if session == morning_session:
                    price = base_price
                elif session == afternoon_session:
                    price = int(base_price * 0.9)  # 10% discount
                else:  # evening
                    price = int(base_price * 1.1)  # 10% premium
                
                PricingMatrix.objects.get_or_create(
                    unit=unit,
                    session=session,
                    day_type=day_type,
                    defaults={
                        'price_per_hour': Decimal(price),
                        'is_active': True
                    }
                )
    print("Created pricing matrix for all units")
    
    # Create slots for the next 7 days
    today = date.today()
    for i in range(7):
        slot_date = today + timedelta(days=i)
        
        for unit in units:
            for session in sessions:
                # Create slots for each session
                start_hour = int(session.start_time.split(':')[0])
                end_hour = int(session.end_time.split(':')[0])
                
                for hour in range(start_hour, end_hour):
                    slot_start = time(hour, 0)
                    slot_end = time(hour + 1, 0)
                    
                    # Get pricing for this slot
                    try:
                        pricing = PricingMatrix.objects.get(
                            unit=unit,
                            session=session,
                            day_type=weekend_type if slot_date.weekday() >= 5 else weekday_type,
                            is_active=True
                        )
                        slot_price = pricing.price_per_hour
                    except PricingMatrix.DoesNotExist:
                        slot_price = unit.turf.default_price_per_hour
                    
                    # Create slot
                    Slot.objects.get_or_create(
                        turf=demo_turf,
                        unit=unit,
                        date=slot_date,
                        start_time=slot_start,
                        end_time=slot_end,
                        session=session,
                        day_type=weekend_type if slot_date.weekday() >= 5 else weekday_type,
                        defaults={
                            'price': slot_price,
                            'is_booked': False,
                            'is_held': False
                        }
                    )
    
    print(f"Created slots for the next 7 days")
    
    # Create another demo turf
    dmart_turf, _ = Turf.objects.get_or_create(
        name='dmart',
        defaults={
            'location': 'NIKOL AHMEDABAD, AHMEDABAD',
            'city': 'Ahmedabad',
            'default_price_per_hour': 800.00,
            'description': 'Multi-sport facility',
            'owner': User.objects.get(username='admin')
        }
    )
    dmart_turf.categories.add(cricket_cat)
    
    # Create single unit for dmart
    yesh1_unit, _ = TurfUnit.objects.get_or_create(
        turf=dmart_turf,
        name='YESH1',
        defaults={
            'description': 'EHKHDHFNEW',
            'is_active': True,
            'order': 1
        }
    )
    
    # Create pricing for dmart
    for session in sessions:
        for day_type in day_types:
            if session == afternoon_session:
                price = 100 if day_type == weekday_type else 120
            elif session == evening_session:
                price = 200 if day_type == weekday_type else 240
            else:
                price = 80 if day_type == weekday_type else 100
            
            PricingMatrix.objects.get_or_create(
                unit=yesh1_unit,
                session=session,
                day_type=day_type,
                defaults={
                    'price_per_hour': Decimal(price),
                    'is_active': True
                }
            )
    
    # Create slots for dmart
    for i in range(7):
        slot_date = today + timedelta(days=i)
        
        for session in sessions:
            start_hour = int(session.start_time.split(':')[0])
            end_hour = int(session.end_time.split(':')[0])
            
            for hour in range(start_hour, end_hour):
                slot_start = time(hour, 0)
                slot_end = time(hour + 1, 0)
                
                try:
                    pricing = PricingMatrix.objects.get(
                        unit=yesh1_unit,
                        session=session,
                        day_type=weekend_type if slot_date.weekday() >= 5 else weekday_type,
                        is_active=True
                    )
                    slot_price = pricing.price_per_hour
                except PricingMatrix.DoesNotExist:
                    slot_price = yesh1_unit.turf.default_price_per_hour
                
                Slot.objects.get_or_create(
                    turf=dmart_turf,
                    unit=yesh1_unit,
                    date=slot_date,
                    start_time=slot_start,
                    end_time=slot_end,
                    session=session,
                    day_type=weekend_type if slot_date.weekday() >= 5 else weekday_type,
                    defaults={
                        'price': slot_price,
                        'is_booked': False,
                        'is_held': False
                    }
                )
    
    print(f"Created second turf: {dmart_turf.name}")
    print("Demo data creation completed successfully!")
    print("\nYou can now:")
    print("1. Run the server: python manage.py runserver")
    print("2. Visit: http://localhost:8000/browse/")
    print("3. Login with admin/admin123")
    print("4. View the demo turfs and units")

if __name__ == '__main__':
    create_demo_data()
