#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth.models import User

# Check for superusers
superusers = User.objects.filter(is_superuser=True)
print(f"Found {superusers.count()} superuser(s):")

for user in superusers:
    print(f"- {user.username} ({user.email})")

if superusers.count() == 0:
    print("\nNo superusers found. You may need to create one with:")
    print("python manage.py createsuperuser")
else:
    print(f"\nYou can login with any of these accounts at /admin/")
