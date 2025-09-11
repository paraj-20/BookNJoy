#!/usr/bin/env python
"""
Test script for multiple slot selection system
Run this to test the new multiple slot booking functionality
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth.models import User
from booking.models import Turf, TurfUnit, Slot, SportCategory, Session, DayType, PricingMatrix
from datetime import datetime, timedelta
import pytz

def test_multiple_slots():
    """Test the multiple slot selection system"""
    print("🧪 Testing Multiple Slot Selection System")
    print("=" * 50)
    
    # Check if we have the necessary data
    try:
        # Get or create test user
        user, created = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'test@example.com',
                'first_name': 'Test',
                'last_name': 'User'
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
            print(f"✅ Created test user: {user.username}")
        else:
            print(f"✅ Found existing test user: {user.username}")
        
        # Check for turfs
        turfs = Turf.objects.all()
        if turfs.exists():
            print(f"✅ Found {turfs.count()} turfs")
            for turf in turfs[:3]:  # Show first 3
                print(f"   - {turf.name} ({turf.location})")
        else:
            print("❌ No turfs found. Please run create_demo_data.py first.")
            return
        
        # Check for units
        units = TurfUnit.objects.all()
        if units.exists():
            print(f"✅ Found {units.count()} units")
            for unit in units[:5]:  # Show first 5
                print(f"   - {unit.name} (Turf: {unit.turf.name})")
        else:
            print("❌ No units found. Please run create_demo_data.py first.")
            return
        
        # Check for slots
        slots = Slot.objects.all()
        if slots.exists():
            print(f"✅ Found {slots.count()} slots")
            available_slots = slots.filter(is_booked=False)
            print(f"   - {available_slots.count()} available slots")
        else:
            print("❌ No slots found. Please run create_demo_data.py first.")
            return
        
        # Check for pricing
        pricing = PricingMatrix.objects.all()
        if pricing.exists():
            print(f"✅ Found {pricing.count()} pricing entries")
        else:
            print("❌ No pricing found. Please run create_demo_data.py first.")
            return
        
        print("\n🎯 System Status: READY")
        print("\n📱 To test the system:")
        print("1. Start the server: python manage.py runserver")
        print("2. Go to: http://localhost:8000/browse/")
        print("3. Login with: testuser/testpass123")
        print("4. Select a turf and unit")
        print("5. Choose multiple slots")
        print("6. Proceed to payment with timer")
        print("7. Test demo payment and receipt")
        
        print("\n🔧 Test Credentials:")
        print(f"   Username: {user.username}")
        print(f"   Password: testpass123")
        print(f"   Email: {user.email}")
        
    except Exception as e:
        print(f"❌ Error testing system: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_multiple_slots()
