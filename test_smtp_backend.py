# Test if SMTP backend is working and PDF attachments are sent
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from booking.models import Booking
from booking.new_email_service import NewEmailService
from django.conf import settings

print("=== Testing Email Backend and PDF Attachment ===")
print(f"Current EMAIL_BACKEND: {settings.EMAIL_BACKEND}")
print(f"EMAIL_HOST: {settings.EMAIL_HOST}")
print(f"EMAIL_PORT: {settings.EMAIL_PORT}")
print(f"EMAIL_HOST_USER: {settings.EMAIL_HOST_USER}")

try:
    booking = Booking.objects.last()
    if booking:
        print(f"\nTesting with booking {booking.id}")
        
        # Test the actual email service method
        print("Testing NewEmailService.send_booking_confirmation_with_pdf...")
        
        # This should trigger the SMTP backend switching
        result = NewEmailService.send_booking_confirmation_with_pdf(booking)
        
        print(f"Email service result: {result}")
        print(f"EMAIL_BACKEND after sending: {settings.EMAIL_BACKEND}")
        
        if result:
            print("SUCCESS: Email service reports success")
        else:
            print("ERROR: Email service reports failure")
            
    else:
        print("ERROR: No bookings found")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
