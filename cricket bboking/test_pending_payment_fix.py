#!/usr/bin/env python
"""
Test script to verify pending payment system imports are working
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

def test_imports():
    """Test that all required imports are working"""
    print("🧪 Testing Pending Payment System Imports")
    print("=" * 50)
    
    try:
        # Test Django model imports
        from django.db.models import Case, When, Value, BooleanField, Exists, OuterRef
        print("✅ Django model imports successful")
        
        # Test our custom models
        from booking.models import PendingPayment, Turf, TurfUnit, Slot, Booking
        print("✅ Custom model imports successful")
        
        # Test views
        from booking.views import create_pending_payment, complete_pending_payment
        print("✅ View imports successful")
        
        print("\n🎯 All imports are working correctly!")
        print("The pending payment system should now function properly.")
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
        print("Please check the import statements in views.py")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False
    
    return True

if __name__ == '__main__':
    test_imports()
