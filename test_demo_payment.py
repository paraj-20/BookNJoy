#!/usr/bin/env python
"""
Test script to verify demo payment functionality
Run this with: python manage.py shell < test_demo_payment.py
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth.models import User
from booking.models import Payment, Booking, Slot, Turf
from booking.payment_service import PaymentService
from django.utils import timezone
from datetime import timedelta

def test_demo_payment():
    """Test demo payment functionality"""
    try:
        print("Testing demo payment functionality...")
        
        # Get or create a test user
        user, created = User.objects.get_or_create(
            username='test_user',
            defaults={
                'email': 'booknjoyconnect07@gmail.com',
                'first_name': 'Test',
                'last_name': 'User'
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
            print(f'Created test user: {user.username}')
        else:
            print(f'Using existing test user: {user.username}')
        
        # Get or create a test turf
        turf, created = Turf.objects.get_or_create(
            name='Test Cricket Ground',
            defaults={
                'description': 'A test cricket ground for testing purposes',
                'address': '123 Test Street, Test City',
                'city': 'Test City',
                'area': 'Test Area',
                'pincode': '123456'
            }
        )
        if created:
            print(f'Created test turf: {turf.name}')
        else:
            print(f'Using existing test turf: {turf.name}')
        
        # Get or create a test slot
        slot, created = Slot.objects.get_or_create(
            turf=turf,
            date=timezone.now().date() + timedelta(days=1),
            start_time=timezone.now().time().replace(hour=10, minute=0, second=0, microsecond=0),
            defaults={
                'end_time': timezone.now().time().replace(hour=12, minute=0, second=0, microsecond=0),
                'price': 1000.00,
                'duration': 2
            }
        )
        if created:
            print(f'Created test slot: {slot}')
        else:
            print(f'Using existing test slot: {slot}')
        
        # Create a test booking
        booking, created = Booking.objects.get_or_create(
            slot=slot,
            user=user,
            defaults={
                'price': 1000.00,
                'status': Booking.STATUS_PENDING
            }
        )
        if created:
            print(f'Created test booking: {booking.id}')
        else:
            print(f'Using existing test booking: {booking.id}')
        
        print(f"\nTesting demo payment for booking {booking.id}...")
        print("=" * 50)
        
        # Test demo payment
        result = PaymentService.create_demo_payment([booking], user)
        
        if result['success']:
            print("✅ Demo payment completed successfully!")
            print(f"Payment ID: {result['payment'].id}")
            print(f"Payment Reference: {result['payment'].reference}")
            print(f"Payment Amount: {result['payment'].amount}")
            print(f"Payment Status: {result['payment'].status}")
            print(f"Booking Status: {booking.status}")
            
            # Check if emails were sent
            print(f"\nChecking email functionality...")
            try:
                from booking.email_service import EmailService
                
                # Test payment receipt email
                receipt_sent = EmailService.send_payment_receipt(result['payment'])
                if receipt_sent:
                    print("✅ Payment receipt email sent successfully!")
                else:
                    print("❌ Payment receipt email failed to send")
                
                # Test booking confirmation email
                confirmation_sent = EmailService.send_booking_confirmation(booking)
                if confirmation_sent:
                    print("✅ Booking confirmation email sent successfully!")
                else:
                    print("❌ Booking confirmation email failed to send")
                    
            except Exception as email_error:
                print(f"❌ Error testing emails: {str(email_error)}")
                
        else:
            print(f"❌ Demo payment failed: {result.get('error', 'Unknown error')}")
            
        print("\n" + "=" * 50)
        print("Demo payment testing completed!")
        
    except Exception as e:
        print(f"❌ Error testing demo payment: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_demo_payment()
