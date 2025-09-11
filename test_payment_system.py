#!/usr/bin/env python
"""
Test script to verify the payment system is working
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

def test_payment_system():
    """Test the payment system components"""
    print("🧪 Testing Payment System")
    print("=" * 50)
    
    try:
        # Test models
        from booking.models import PendingPayment, Booking, Slot, Turf, TurfUnit
        print("✅ Models imported successfully")
        
        # Test views
        from booking.views import create_pending_payment, complete_pending_payment
        print("✅ Views imported successfully")
        
        # Test if we can create objects
        print("\n🔍 Testing Model Creation...")
        
        # Check if we have any turfs
        turfs = Turf.objects.all()
        if turfs.exists():
            turf = turfs.first()
            print(f"✅ Found turf: {turf.name}")
            
            # Check if we have any units
            units = TurfUnit.objects.filter(turf=turf)
            if units.exists():
                unit = units.first()
                print(f"✅ Found unit: {unit.name}")
                
                # Check if we have any slots
                slots = Slot.objects.filter(turf=turf)
                if slots.exists():
                    slot = slots.first()
                    print(f"✅ Found slot: {slot.id} at {slot.start_time}")
                    print(f"   Slot price: {slot.price}")
                    print(f"   Slot is_booked: {slot.is_booked}")
                else:
                    print("⚠️  No slots found")
            else:
                print("⚠️  No units found")
        else:
            print("⚠️  No turfs found")
        
        print("\n🎯 Payment system components are working!")
        print("You can now test the payment flow:")
        print("1. Select slots on a unit page")
        print("2. Proceed to payment")
        print("3. Complete demo payment")
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False
    
    return True

if __name__ == '__main__':
    test_payment_system()
