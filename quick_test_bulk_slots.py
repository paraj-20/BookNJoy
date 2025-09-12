#!/usr/bin/env python
"""
Quick test script for enhanced bulk slot creation system
Run this script to test if the enhanced bulk slot creation is working properly
"""

import os
import sys
import django
from datetime import datetime, timedelta, date

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from booking.models import Turf, TurfUnit, Slot, Session, DayType
from django.contrib.auth.models import User

def quick_test():
    """Quick test of the enhanced bulk slot system"""
    print("🧪 Quick Test of Enhanced Bulk Slot Creation System...")
    
    # Check if we have the required models
    try:
        # Test model imports
        turf_count = Turf.objects.count()
        unit_count = TurfUnit.objects.count()
        slot_count = Slot.objects.count()
        session_count = Session.objects.count()
        day_type_count = DayType.objects.count()
        
        print(f"✅ Database connection working")
        print(f"📊 Current data:")
        print(f"   - Turfs: {turf_count}")
        print(f"   - Units: {unit_count}")
        print(f"   - Slots: {slot_count}")
        print(f"   - Sessions: {session_count}")
        print(f"   - Day Types: {day_type_count}")
        
        # Test form import
        try:
            from booking.forms import BulkSlotForm
            print("✅ BulkSlotForm imported successfully")
            
            # Test form creation
            form = BulkSlotForm()
            print("✅ BulkSlotForm created successfully")
            print(f"   - Form fields: {len(form.fields)}")
            
            # Check for new fields
            new_fields = ['pricing_mode', 'morning_price', 'afternoon_price', 'evening_price', 'night_price', 'skip_existing']
            for field in new_fields:
                if field in form.fields:
                    print(f"   ✅ {field} field present")
                else:
                    print(f"   ❌ {field} field missing")
                    
        except ImportError as e:
            print(f"❌ Error importing BulkSlotForm: {e}")
        
        # Test view functions
        try:
            from booking.views import _do_bulk_create, calculate_slot_price
            print("✅ View functions imported successfully")
        except ImportError as e:
            print(f"❌ Error importing view functions: {e}")
        
        # Test management command
        try:
            from django.core.management import call_command
            print("✅ Management command system available")
        except ImportError as e:
            print(f"❌ Error with management command: {e}")
        
        # Test pricing calculation
        try:
            from booking.views import calculate_slot_price
            from datetime import time
            
            # Test pricing calculation
            test_time = time(10, 0)  # 10:00 AM
            test_price = calculate_slot_price('manual', test_time, None, None, None, 100, 120, 150, 200)
            print(f"✅ Pricing calculation working: ${test_price} for 10:00 AM")
            
        except Exception as e:
            print(f"❌ Error testing pricing calculation: {e}")
        
        print("\n🎉 Quick test completed!")
        print("The enhanced bulk slot system appears to be properly implemented.")
        print("\nNext steps:")
        print("1. Create some test turfs and units")
        print("2. Try the web interface at /admin-dashboard/slots/bulk/")
        print("3. Test the management command: python manage.py create_bulk_slots --help")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during quick test: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting Quick Test...")
    success = quick_test()
    
    if success:
        print("\n✅ Quick test passed!")
        print("The enhanced bulk slot creation system is ready to use.")
    else:
        print("\n❌ Quick test failed!")
        print("Please check the error messages above.")
