import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth.models import User
from booking.models import Profile

# Find and change Yesh9898 to owner
try:
    user = User.objects.get(username='Yesh9898')
    print(f"Found user: {user.username}")
    
    profile, created = Profile.objects.get_or_create(user=user)
    profile.role = 'owner'
    profile.save()
    
    print(f"✓ Changed {user.username} to OWNER role")
    print(f"✓ Now logout and login again to see Owner Dashboard")
    
except User.DoesNotExist:
    print("User Yesh9898 not found")
    print("Available users:")
    for u in User.objects.all()[:5]:
        print(f"- {u.username}")
