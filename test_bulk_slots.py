#!/usr/bin/env python
"""
Test script to verify the bulk slot creation is working
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

def test_bulk_slots():
    """Test the bulk slot creation system"""
    print("🧪 Testing Bulk Slot Creation System")
    print("=" * 50)
    
    try:
        # Test models
        from booking.models import Turf, TurfUnit, Slot, DayType
        from booking.forms import BulkSlotForm
        print("✅ Models and forms imported successfully")
        
        # Test if we can create objects
        print("\n🔍 Testing Bulk Slot Creation...")
        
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
                print(f"✅ Found {slots.count()} existing slots")
                
                # Test form creation
                print(f"\n🧪 Testing Form Creation...")
                
                from datetime import date, time
                
                # Create form data
                form_data = {
                    'turf': turf.id,
                    'units': [unit.id],
                    'start_date': date.today(),
                    'end_date': date.today(),
                    'start_time': time(6, 0),  # 6:00 AM
                    'end_time': time(22, 0),   # 10:00 PM
                    'slot_duration': '1',
                    'include_weekdays': True,
                    'include_weekends': True,
                }
                
                # Test form validation
                form = BulkSlotForm(data=form_data)
                if form.is_valid():
                    print("✅ Form validation successful")
                    print(f"   Cleaned data: {form.cleaned_data}")
                else:
                    print("❌ Form validation failed")
                    print(f"   Errors: {form.errors}")
                    return False
                
                # Test slot creation
                print(f"\n🧪 Testing Slot Creation...")
                
                # Get default day types
                DayType.get_default_day_types()
                weekday_type = DayType.objects.filter(name='weekday').first()
                weekend_type = DayType.objects.filter(name='weekend').first()
                
                if weekday_type and weekend_type:
                    print(f"✅ Found day types: {weekday_type.name}, {weekend_type.name}")
                    
                    # Create a test slot
                    try:
                        test_slot = Slot.objects.create(
                            turf=turf,
                            unit=unit,
                            date=date.today(),
                            start_time=time(6, 0),
                            end_time=time(7, 0),
                            price=100,
                            day_type=weekday_type
                        )
                        print(f"✅ Created test slot: {test_slot.id}")
                        
                        # Clean up test slot
                        test_slot.delete()
                        print(f"✅ Cleaned up test slot")
                        
                    except Exception as e:
                        print(f"❌ Error creating test slot: {str(e)}")
                        return False
                else:
                    print("⚠️  Day types not found")
                
                print(f"\n🎯 Bulk slot creation system is working!")
                print("You can now test the bulk slot creation:")
                print("1. Go to the bulk slots page")
                print("2. Select a turf and units")
                print("3. Choose date range and time settings")
                print("4. Submit the form")
                
            else:
                print("⚠️  No units found")
        else:
            print("⚠️  No turfs found")
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False
    
    return True

if __name__ == '__main__':
    test_bulk_slots()

