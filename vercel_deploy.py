#!/usr/bin/env python
"""
Vercel deployment script
This script runs after deployment to set up the database
"""

import os
import sys
import django
from django.core.management import execute_from_command_line

def main():
    # Set up Django environment
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
    django.setup()
    
    print("Starting Vercel deployment setup...")
    
    # Run migrations
    print("Running database migrations...")
    try:
        execute_from_command_line(['manage.py', 'migrate', '--noinput'])
        print("Migrations completed successfully")
    except Exception as e:
        print(f"Migration error: {e}")
        return
    
    # Collect static files
    print("Collecting static files...")
    try:
        execute_from_command_line(['manage.py', 'collectstatic', '--noinput'])
        print("Static files collected successfully")
    except Exception as e:
        print(f"Static files collection error: {e}")
    
    # Create superuser if it doesn't exist
    print("Checking for superuser...")
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        if not User.objects.filter(username='admin').exists():
            print("Creating default superuser...")
            User.objects.create_superuser(
                username='admin',
                email='admin@booknjoy.com',
                password='admin123'  # Change this in production!
            )
            print("Superuser created: admin/admin123")
        else:
            print("Superuser already exists")
    except Exception as e:
        print(f"Superuser creation error: {e}")
    
    print("Vercel deployment setup completed!")

if __name__ == '__main__':
    main()
