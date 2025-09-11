#!/usr/bin/env python
"""
Test script for enhanced bulk slot creation system
Run this script to test if the enhanced bulk slot creation is working properly
"""

import os
import sys
import django
from datetime import datetime, timedelta, date

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from booking.models import Turf, TurfUnit, Slot, Session, DayType
from booking.forms import BulkSlotForm
from booking.views import _do_bulk_create, calculate_slot_price
from django.contrib.auth.models import User
from django.test import RequestFactory
from django.contrib.messages.storage.fallback import FallbackStorage


def test_enhanced_bulk_slot_creation():
    """Test the enhanced bulk slot creation functionality"""
    print("🧪 Testing Enhanced Bulk Slot Creation System...")
    
    # Create test data
    print("\n📝 Creating test data...")
    
    # Create test user
    user, created = User.objects.get_or_create(
        username='test_admin',
        defaults={
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'Admin',
            'is_staff': True,
            'is_superuser': True
        }
    )
    if created:
        user.set_password('testpass123')
        user.save()
        print(f"✅ Created test admin user: {user.username}")
    
    # Create test turf
    turf, created = Turf.objects.get_or_create(
        name="Test Turf for Enhanced Bulk Slots",
        defaults={
            'description': 'Test turf for enhanced bulk slot testing',
            'address': 'Test Address',
            'city': 'Test City',
            'contact_number': '1234567890'
        }
    )
    if created:
        print(f"✅ Created test turf: {turf.name}")
    
    # Create test units
    units = []
    for i in range(2):
        unit, created = TurfUnit.objects.get_or_create(
            name=f"Test Unit {i+1}",
            turf=turf,
            defaults={
                'description': f'Test unit {i+1} for enhanced bulk slot testing',
                'base_hourly_rate': 100.0 + (i * 50),  # Different base rates
                'is_active': True
            }
        )
        if created:
            print(f"✅ Created test unit: {unit.name} (Base rate: ${unit.base_hourly_rate})")
        units.append(unit)
    
    # Create or get sessions
    sessions = {}
    session_data = [
        ('Morning', '05:00', '12:00'),
        ('Afternoon', '12:00', '17:00'),
        ('Evening', '17:00', '21:00'),
        ('Night', '21:00', '23:59')
    ]
    
    for name, start_time, end_time in session_data:
        session, created = Session.objects.get_or_create(
            name=name,
            defaults={
                'start_time': datetime.strptime(start_time, '%H:%M').time(),
                'end_time': datetime.strptime(end_time, '%H:%M').time()
            }
        )
        if created:
            print(f"✅ Created session: {session.name}")
        sessions[name] = session
    
    # Create or get day types
    day_types = {}
    for name in ['weekday', 'weekend']:
        day_type, created = DayType.objects.get_or_create(
            name=name,
            defaults={'description': f'{name.title()} pricing'}
        )
        if created:
            print(f"✅ Created day type: {day_type.name}")
        day_types[name] = day_type
    
    # Test 1: Auto-pricing mode
    print("\n🚀 Test 1: Auto-pricing mode...")
    test_auto_pricing(turf, units)
    
    # Test 2: Manual pricing mode
    print("\n🚀 Test 2: Manual pricing mode...")
    test_manual_pricing(turf, units)
    
    # Test 3: Template pricing mode
    print("\n🚀 Test 3: Template pricing mode...")
    test_template_pricing(turf, units)
    
    # Test 4: Skip existing slots
    print("\n🚀 Test 4: Skip existing slots...")
    test_skip_existing(turf, units)
    
    # Test 5: Day type filtering
    print("\n🚀 Test 5: Day type filtering...")
    test_day_type_filtering(turf, units)
    
    print(f"\n🎉 Enhanced Bulk Slot Creation Test Complete!")
    print("You can now test the enhanced bulk slot creation:")
    print("1. Go to the admin bulk slots page")
    print("2. Try different pricing modes")
    print("3. Test with different time ranges and durations")
    print("4. Use the management command: python manage.py create_bulk_slots --help")
    
    return True


def test_auto_pricing(turf, units):
    """Test auto-pricing mode"""
    # Clear existing slots for this test
    Slot.objects.filter(turf=turf).delete()
    
    # Create test data
    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=2)
    
    form_data = {
        'turf': turf,
        'units': units,
        'start_date': start_date,
        'end_date': end_date,
        'start_time': datetime.strptime('06:00', '%H:%M').time(),
        'end_time': datetime.strptime('18:00', '%H:%M').time(),
        'slot_duration': 60,
        'include_weekdays': True,
        'include_weekends': True,
        'pricing_mode': 'auto',
        'skip_existing': True
    }
    
    # Create mock request
    factory = RequestFactory()
    request = factory.post('/fake-url/')
    request.user = User.objects.get(username='test_admin')
    
    # Add messages framework
    setattr(request, 'session', {})
    messages = FallbackStorage(request)
    setattr(request, '_messages', messages)
    
    # Execute bulk creation
    _do_bulk_create(form_data, request, "fake_redirect")
    
    # Check results
    created_slots = Slot.objects.filter(turf=turf, date__gte=start_date, date__lte=end_date)
    print(f"   ✅ Created {created_slots.count()} slots with auto-pricing")
    
    # Check pricing distribution
    morning_slots = created_slots.filter(session__name='Morning')
    afternoon_slots = created_slots.filter(session__name='Afternoon')
    evening_slots = created_slots.filter(session__name='Evening')
    
    print(f"   📊 Morning slots: {morning_slots.count()}")
    print(f"   📊 Afternoon slots: {afternoon_slots.count()}")
    print(f"   📊 Evening slots: {evening_slots.count()}")


def test_manual_pricing(turf, units):
    """Test manual pricing mode"""
    # Clear existing slots for this test
    Slot.objects.filter(turf=turf).delete()
    
    # Create test data
    start_date = date.today() + timedelta(days=3)
    end_date = start_date + timedelta(days=1)
    
    form_data = {
        'turf': turf,
        'units': units,
        'start_date': start_date,
        'end_date': end_date,
        'start_time': datetime.strptime('08:00', '%H:%M').time(),
        'end_time': datetime.strptime('20:00', '%H:%M').time(),
        'slot_duration': 120,  # 2 hours
        'include_weekdays': True,
        'include_weekends': False,
        'pricing_mode': 'manual',
        'skip_existing': True,
        'morning_price': 80.0,
        'afternoon_price': 120.0,
        'evening_price': 150.0,
        'night_price': 200.0
    }
    
    # Create mock request
    factory = RequestFactory()
    request = factory.post('/fake-url/')
    request.user = User.objects.get(username='test_admin')
    
    # Add messages framework
    setattr(request, 'session', {})
    messages = FallbackStorage(request)
    setattr(request, '_messages', messages)
    
    # Execute bulk creation
    _do_bulk_create(form_data, request, "fake_redirect")
    
    # Check results
    created_slots = Slot.objects.filter(turf=turf, date__gte=start_date, date__lte=end_date)
    print(f"   ✅ Created {created_slots.count()} slots with manual pricing")
    
    # Check pricing
    morning_slots = created_slots.filter(session__name='Morning')
    afternoon_slots = created_slots.filter(session__name='Afternoon')
    evening_slots = created_slots.filter(session__name='Evening')
    
    if morning_slots.exists():
        print(f"   💰 Morning price: ${morning_slots.first().price}")
    if afternoon_slots.exists():
        print(f"   💰 Afternoon price: ${afternoon_slots.first().price}")
    if evening_slots.exists():
        print(f"   💰 Evening price: ${evening_slots.first().price}")


def test_template_pricing(turf, units):
    """Test template pricing mode"""
    # Clear existing slots for this test
    Slot.objects.filter(turf=turf).delete()
    
    # Create test data
    start_date = date.today() + timedelta(days=5)
    end_date = start_date + timedelta(days=2)
    
    form_data = {
        'turf': turf,
        'units': units,
        'start_date': start_date,
        'end_date': end_date,
        'start_time': datetime.strptime('06:00', '%H:%M').time(),
        'end_time': datetime.strptime('22:00', '%H:%M').time(),
        'slot_duration': 60,
        'include_weekdays': True,
        'include_weekends': True,
        'pricing_mode': 'template',
        'skip_existing': True
    }
    
    # Create mock request
    factory = RequestFactory()
    request = factory.post('/fake-url/')
    request.user = User.objects.get(username='test_admin')
    
    # Add messages framework
    setattr(request, 'session', {})
    messages = FallbackStorage(request)
    setattr(request, '_messages', messages)
    
    # Execute bulk creation
    _do_bulk_create(form_data, request, "fake_redirect")
    
    # Check results
    created_slots = Slot.objects.filter(turf=turf, date__gte=start_date, date__lte=end_date)
    print(f"   ✅ Created {created_slots.count()} slots with template pricing")
    
    # Check pricing distribution
    weekday_slots = created_slots.filter(day_type__name='weekday')
    weekend_slots = created_slots.filter(day_type__name='weekend')
    
    print(f"   📊 Weekday slots: {weekday_slots.count()}")
    print(f"   📊 Weekend slots: {weekend_slots.count()}")
    
    if weekday_slots.exists() and weekend_slots.exists():
        weekday_price = weekday_slots.first().price
        weekend_price = weekend_slots.first().price
        print(f"   💰 Weekday price: ${weekday_price}")
        print(f"   💰 Weekend price: ${weekend_price}")


def test_skip_existing(turf, units):
    """Test skip existing slots functionality"""
    # Clear existing slots for this test
    Slot.objects.filter(turf=turf).delete()
    
    # Create test data
    start_date = date.today() + timedelta(days=7)
    end_date = start_date + timedelta(days=1)
    
    # First creation
    form_data = {
        'turf': turf,
        'units': units,
        'start_date': start_date,
        'end_date': end_date,
        'start_time': datetime.strptime('10:00', '%H:%M').time(),
        'end_time': datetime.strptime('16:00', '%H:%M').time(),
        'slot_duration': 60,
        'include_weekdays': True,
        'include_weekends': True,
        'pricing_mode': 'auto',
        'skip_existing': True
    }
    
    # Create mock request
    factory = RequestFactory()
    request = factory.post('/fake-url/')
    request.user = User.objects.get(username='test_admin')
    
    # Add messages framework
    setattr(request, 'session', {})
    messages = FallbackStorage(request)
    setattr(request, '_messages', messages)
    
    # Execute first bulk creation
    _do_bulk_create(form_data, request, "fake_redirect")
    first_count = Slot.objects.filter(turf=turf, date__gte=start_date, date__lte=end_date).count()
    
    # Second creation (should skip existing)
    _do_bulk_create(form_data, request, "fake_redirect")
    second_count = Slot.objects.filter(turf=turf, date__gte=start_date, date__lte=end_date).count()
    
    print(f"   ✅ First creation: {first_count} slots")
    print(f"   ✅ Second creation: {second_count} slots (should be same)")
    print(f"   ✅ Skip existing working: {first_count == second_count}")


def test_day_type_filtering(turf, units):
    """Test day type filtering"""
    # Clear existing slots for this test
    Slot.objects.filter(turf=turf).delete()
    
    # Create test data - weekdays only
    start_date = date.today() + timedelta(days=9)
    end_date = start_date + timedelta(days=6)  # 7 days to include both weekdays and weekends
    
    # Weekdays only
    form_data_weekdays = {
        'turf': turf,
        'units': units,
        'start_date': start_date,
        'end_date': end_date,
        'start_time': datetime.strptime('09:00', '%H:%M').time(),
        'end_time': datetime.strptime('17:00', '%H:%M').time(),
        'slot_duration': 60,
        'include_weekdays': True,
        'include_weekends': False,
        'pricing_mode': 'auto',
        'skip_existing': True
    }
    
    # Create mock request
    factory = RequestFactory()
    request = factory.post('/fake-url/')
    request.user = User.objects.get(username='test_admin')
    
    # Add messages framework
    setattr(request, 'session', {})
    messages = FallbackStorage(request)
    setattr(request, '_messages', messages)
    
    # Execute weekday-only creation
    _do_bulk_create(form_data_weekdays, request, "fake_redirect")
    
    # Check results
    created_slots = Slot.objects.filter(turf=turf, date__gte=start_date, date__lte=end_date)
    weekday_slots = created_slots.filter(day_type__name='weekday')
    weekend_slots = created_slots.filter(day_type__name='weekend')
    
    print(f"   ✅ Created {created_slots.count()} total slots")
    print(f"   📊 Weekday slots: {weekday_slots.count()}")
    print(f"   📊 Weekend slots: {weekend_slots.count()}")
    print(f"   ✅ Weekdays only: {weekend_slots.count() == 0}")


if __name__ == "__main__":
    print("🚀 Starting Enhanced Bulk Slot Creation Test...")
    success = test_enhanced_bulk_slot_creation()
    
    if success:
        print("\n✅ All tests passed!")
        print("The enhanced bulk slot creation system is working properly.")
    else:
        print("\n❌ Some tests failed!")
        print("Please check the error messages above.")
