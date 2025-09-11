#!/usr/bin/env python
"""
Check if the order field exists in TurfUnit model
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.db import connection
from booking.models import TurfUnit

def check_order_field():
    """Check if the order field exists in TurfUnit model"""
    print("🔍 Checking TurfUnit Model Fields...")
    print("=" * 50)
    
    # Get model fields
    model_fields = TurfUnit._meta.get_fields()
    field_names = [field.name for field in model_fields]
    
    print(f"📋 TurfUnit Model Fields:")
    for field in model_fields:
        print(f"   - {field.name}: {field.__class__.__name__}")
    
    print(f"\n🔍 Checking for 'order' field:")
    if 'order' in field_names:
        print("   ✅ 'order' field exists in model")
    else:
        print("   ❌ 'order' field NOT found in model")
    
    # Check database schema
    print(f"\n🗄️  Checking Database Schema...")
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA table_info(booking_turfunit)")
        columns = cursor.fetchall()
        
        print(f"   Database columns:")
        for col in columns:
            print(f"     - {col[1]} ({col[2]})")
        
        # Check if order column exists
        order_exists = any(col[1] == 'order' for col in columns)
        if order_exists:
            print("   ✅ 'order' column exists in database")
        else:
            print("   ❌ 'order' column NOT found in database")
    
    # Try to query with order field
    print(f"\n🧪 Testing Order Field Query...")
    try:
        units = TurfUnit.objects.all().order_by('order')
        print(f"   ✅ Order by 'order' query successful: {units.count()} units")
    except Exception as e:
        print(f"   ❌ Order by 'order' query failed: {e}")
    
    # Try to query without order field
    try:
        units = TurfUnit.objects.all().order_by('name')
        print(f"   ✅ Order by 'name' query successful: {units.count()} units")
    except Exception as e:
        print(f"   ❌ Order by 'name' query failed: {e}")

if __name__ == "__main__":
    check_order_field()
    print("\n" + "=" * 50)
    print("Check complete!")
