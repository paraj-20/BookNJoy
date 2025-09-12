#!/usr/bin/env python
"""
Database setup script for production deployment
Run this script after setting up your PostgreSQL database
"""

import os
import sys
import django
from django.core.management import execute_from_command_line

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

def setup_database():
    """Set up the database with initial data"""
    print("Setting up database...")
    
    # Run migrations
    print("Running migrations...")
    execute_from_command_line(['manage.py', 'migrate'])
    
    # Create superuser if it doesn't exist
    from django.contrib.auth import get_user_model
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
    
    # Create sample data
    print("Creating sample data...")
    try:
        from booking.management.commands.sample_data import Command
        command = Command()
        command.handle()
        print("Sample data created successfully")
    except Exception as e:
        print(f"Error creating sample data: {e}")
    
    print("Database setup completed!")

if __name__ == '__main__':
    setup_database()
