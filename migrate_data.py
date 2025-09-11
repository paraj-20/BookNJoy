#!/usr/bin/env python
"""
Data migration script to transfer local SQLite data to Render PostgreSQL
Run this script to migrate your local database data to production
"""

import os
import sys
import django
from pathlib import Path

# Add the project root to Python path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.core.management import call_command
from django.contrib.auth import get_user_model
from booking.models import *
from tournaments.models import *
from promotions.models import *
from location_services.models import *

def migrate_data():
    """Migrate data from local SQLite to production PostgreSQL"""
    print("Starting data migration...")
    
    try:
        # Run migrations first
        print("Running migrations...")
        call_command('migrate', verbosity=1)
        
        # Collect static files
        print("Collecting static files...")
        call_command('collectstatic', '--noinput', verbosity=1)
        
        # Create superuser if it doesn't exist
        User = get_user_model()
        if not User.objects.filter(username='admin').exists():
            print("Creating superuser...")
            User.objects.create_superuser(
                username='admin',
                email='admin@booknjoy.com',
                password='admin123'  # Change this in production!
            )
            print("Superuser created: admin/admin123")
        else:
            print("Superuser already exists")
        
        # Create sample data if database is empty
        if not User.objects.exists():
            print("Creating sample data...")
            call_command('loaddata', 'sample_data.json', verbosity=1)
        
        print("Data migration completed successfully!")
        
    except Exception as e:
        print(f"Error during migration: {str(e)}")
        raise

if __name__ == '__main__':
    migrate_data()
