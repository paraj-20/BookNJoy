#!/usr/bin/env python
"""
Test script to verify demo payment email functionality
Run this script to test if emails are being sent properly for demo payments
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth.models import User
from booking.models import Booking, Payment, Slot, Turf, TurfUnit
from booking.payment_service import PaymentService
from booking.email_service import EmailService
from datetime import date, time, timedelta

def test_demo_payment_emails():
    """Test demo payment email functionality"""
    print("🧪 Testing Demo Payment Email Functionality")
    print("=" * 50)
    
    try:
        # Get or create a test user
        user, created = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'test@example.com',
                'first_name': 'Test',
                'last_name': 'User'
            }
        )
        
        if created:
            print(f"✅ Created test user: {user.username}")
        else:
            print(f"✅ Using existing test user: {user.username}")
        
        # Get or create a test turf
        turf, created = Turf.objects.get_or_create(
            name='Test Turf',
            defaults={
                'location': 'Test Location',
                'city': 'Test City',
                'owner': user
            }
        )
        
        if created:
            print(f"✅ Created test turf: {turf.name}")
        else:
            print(f"✅ Using existing test turf: {turf.name}")
        
        # Get or create a test unit
        unit, created = TurfUnit.objects.get_or_create(
            turf=turf,
            name='Test Unit',
            defaults={
                'is_active': True,
                'order': 1
            }
        )
        
        if created:
            print(f"✅ Created test unit: {unit.name}")
        else:
            print(f"✅ Using existing test unit: {unit.name}")
        
        # Create a test slot
        tomorrow = date.today() + timedelta(days=1)
        slot, created = Slot.objects.get_or_create(
            turf=turf,
            unit=unit,
            date=tomorrow,
            start_time=time(10, 0),
            end_time=time(11, 0),
            defaults={
                'price': 500,
                'is_booked': False
            }
        )
        
        if created:
            print(f"✅ Created test slot: {slot}")
        else:
            print(f"✅ Using existing test slot: {slot}")
        
        # Create a test booking
        booking, created = Booking.objects.get_or_create(
            user=user,
            slot=slot,
            defaults={
                'price': 500,
                'status': Booking.STATUS_PENDING
            }
        )
        
        if created:
            print(f"✅ Created test booking: {booking.id}")
        else:
            print(f"✅ Using existing test booking: {booking.id}")
        
        print("\n🔧 Testing Demo Payment Service...")
        
        # Test the demo payment service
        result = PaymentService.create_demo_payment([booking], user)
        
        if result['success']:
            print("✅ Demo payment created successfully!")
            print(f"   Payment ID: {result['payment'].id}")
            print(f"   Payment Reference: {result['payment'].reference}")
            print(f"   Payment Amount: ₹{result['payment'].amount}")
            print(f"   Payment Status: {result['payment'].status}")
            print(f"   Booking Status: {booking.status}")
            
            # Test individual email functions
            print("\n📧 Testing Email Functions...")
            
            # Test payment receipt email
            print("   Testing payment receipt email...")
            receipt_sent = EmailService.send_payment_receipt(result['payment'])
            if receipt_sent:
                print("   ✅ Payment receipt email sent successfully!")
            else:
                print("   ❌ Payment receipt email failed to send")
            
            # Test booking confirmation email
            print("   Testing booking confirmation email...")
            confirmation_sent = EmailService.send_booking_confirmation(booking)
            if confirmation_sent:
                print("   ✅ Booking confirmation email sent successfully!")
            else:
                print("   ❌ Booking confirmation email failed to send")
            
            print(f"\n📧 Email Test Results:")
            print(f"   Payment Receipt: {'✅ Sent' if receipt_sent else '❌ Failed'}")
            print(f"   Booking Confirmation: {'✅ Sent' if confirmation_sent else '❌ Failed'}")
            
        else:
            print(f"❌ Demo payment failed: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 50)
    print("🎯 Demo Payment Email Test Completed!")
    print("\n💡 Check your email inbox for the test emails.")
    print("   If you don't receive emails, check:")
    print("   1. Email settings in settings.py")
    print("   2. Gmail app password is correct")
    print("   3. Check spam folder")
    print("   4. Check console logs for error messages")

if __name__ == "__main__":
    test_demo_payment_emails()
