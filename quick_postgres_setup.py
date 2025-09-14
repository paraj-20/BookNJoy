#!/usr/bin/env python
"""
Quick PostgreSQL Setup Script
"""
import os
import sys
import django
from pathlib import Path

# Add project to path
BASE_DIR = Path(__file__).resolve().parent
project_path = BASE_DIR / "cricket bboking"
sys.path.insert(0, str(project_path))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.core.management import call_command
from django.contrib.auth import get_user_model

def quick_setup():
    """Quick setup for PostgreSQL"""
    print("🚀 Quick PostgreSQL Setup...")
    
    # Run migrations
    print("📋 Running migrations...")
    call_command('migrate', verbosity=0)
    
    # Create superuser
    print("👤 Creating admin user...")
    User = get_user_model()
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser(
            username='admin',
            email='admin@booknjoy.com',
            password='admin123'
        )
        print("✅ Admin created: admin/admin123")
    
    print("✅ Setup complete!")

if __name__ == '__main__':
    quick_setup()
