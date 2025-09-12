import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth.models import User
from booking.models import Profile

# Create owner account
username = 'hiraniyesh9898'
email = 'hiraniyesh9898@gmail.com'
password = 'hiraniyesh123'  # You can change this password

print("=== Creating Owner Account ===")

try:
    # Check if user already exists
    if User.objects.filter(username=username).exists():
        print(f"❌ Username '{username}' already exists")
        user = User.objects.get(username=username)
        print(f"   Current role: {user.profile.role if hasattr(user, 'profile') else 'No profile'}")
    elif User.objects.filter(email=email).exists():
        print(f"❌ Email '{email}' already exists")
        user = User.objects.get(email=email)
        print(f"   Username: {user.username}")
        print(f"   Current role: {user.profile.role if hasattr(user, 'profile') else 'No profile'}")
    else:
        # Create new user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name='Hirani',
            last_name='Yesh'
        )
        print(f"✅ User created: {user.username}")
    
    # Create or update profile with owner role
    profile, created = Profile.objects.get_or_create(user=user)
    profile.role = 'owner'
    profile.save()
    
    print(f"✅ Profile updated: Role = {profile.role}")
    print(f"✅ Email: {user.email}")
    print(f"✅ Password: {password}")
    print(f"✅ Full name: {user.first_name} {user.last_name}")
    
    print(f"\n🎯 Login Details:")
    print(f"   Username: {username}")
    print(f"   Password: {password}")
    print(f"   Email: {email}")
    print(f"   Role: OWNER")
    
    print(f"\n🔗 Login URL: http://10.209.68.17:8000/login/")
    
except Exception as e:
    print(f"❌ Error: {str(e)}")
