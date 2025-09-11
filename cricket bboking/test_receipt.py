import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth.models import User
from booking.models import Booking, Profile

# Test receipt access
print("=== Testing Receipt Access ===")

# Get admin user
admin_user = User.objects.filter(is_superuser=True).first()
if admin_user:
    print(f"Admin user: {admin_user.username}")
    print(f"Admin role: {admin_user.profile.role if hasattr(admin_user, 'profile') else 'No profile'}")
else:
    print("No admin user found")

# Get bookings
bookings = Booking.objects.all()
print(f"\nTotal bookings: {bookings.count()}")

for booking in bookings:
    print(f"\nBooking {booking.id}:")
    print(f"  User: {booking.user.username}")
    print(f"  Status: {booking.status}")
    print(f"  Slot: {booking.slot.turf.name if booking.slot else 'No slot'}")
    print(f"  Payment: {booking.payment.id if booking.payment else 'No payment'}")

# Test URL generation
print(f"\n=== Receipt URLs ===")
for booking in bookings:
    receipt_url = f"/booking/{booking.id}/receipt/"
    print(f"Booking {booking.id} receipt URL: {receipt_url}")
