# Test the new PDF download URL approach
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from booking.models import Booking
from booking.new_email_service import NewEmailService

print("=== Testing PDF Download URL Approach ===")

try:
    booking = Booking.objects.last()
    if booking:
        print(f"Testing with booking {booking.id}")
        
        # Test the new email service method
        print("Testing NewEmailService.send_booking_confirmation_with_pdf...")
        
        result = NewEmailService.send_booking_confirmation_with_pdf(booking)
        
        print(f"Email service result: {result}")
        
        if result:
            print("SUCCESS: Email with PDF download URL sent!")
            print("Check your email - you should see a download button instead of attachment.")
        else:
            print("ERROR: Email service reports failure")
            
    else:
        print("ERROR: No bookings found")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
