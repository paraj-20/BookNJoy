#!/usr/bin/env python
"""
Test script to check if the admin form is working properly
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.admin.sites import AdminSite
from booking.admin import SlotAdmin, SlotAdminForm
from booking.models import Slot, Turf, TurfUnit

def test_admin_form():
    """Test the admin form to see if it's working properly"""
    print("🧪 Testing Admin Form...")
    print("=" * 50)
    
    # Create a mock admin site
    admin_site = AdminSite()
    
    # Create the admin class
    slot_admin = SlotAdmin(Slot, admin_site)
    
    # Test form creation
    try:
        # Test form without instance (new slot)
        form = SlotAdminForm()
        print("✅ Form created successfully without instance")
        
        # Check form fields
        print(f"📋 Form fields:")
        for field_name, field in form.fields.items():
            print(f"   - {field_name}: {field.__class__.__name__}")
            if hasattr(field, 'queryset'):
                print(f"     Queryset: {field.queryset.count()} objects")
        
        # Test form with instance
        turf = Turf.objects.first()
        if turf:
            slot = Slot.objects.create(
                turf=turf,
                unit=TurfUnit.objects.filter(turf=turf).first(),
                date='2025-01-01',
                start_time='10:00:00',
                end_time='11:00:00'
            )
            
            form_with_instance = SlotAdminForm(instance=slot)
            print(f"✅ Form created successfully with instance (turf: {turf.name})")
            
            # Check unit field queryset
            unit_field = form_with_instance.fields['unit']
            print(f"   Unit field queryset: {unit_field.queryset.count()} units")
            
            # Clean up test slot
            slot.delete()
        else:
            print("⚠️  No turfs found in database")
            
    except Exception as e:
        print(f"❌ Error creating form: {e}")
        import traceback
        traceback.print_exc()
    
    # Test form validation
    print(f"\n🔍 Testing Form Validation...")
    try:
        # Create a test turf and unit
        turf = Turf.objects.first()
        if turf:
            unit = TurfUnit.objects.filter(turf=turf).first()
            if unit:
                # Test form data
                form_data = {
                    'turf': turf.id,
                    'unit': unit.id,
                    'date': '2025-01-01',
                    'start_time': '10:00:00',
                    'end_time': '11:00:00',
                    'create_bulk': False,
                    'smart_distribution': True,
                    'manual_override': False
                }
                
                form = SlotAdminForm(data=form_data)
                if form.is_valid():
                    print("✅ Form validation successful")
                    print(f"   Cleaned data: {form.cleaned_data}")
                else:
                    print("❌ Form validation failed")
                    print(f"   Errors: {form.errors}")
            else:
                print("⚠️  No units found for turf")
        else:
            print("⚠️  No turfs found in database")
            
    except Exception as e:
        print(f"❌ Error testing form validation: {e}")
        import traceback
        traceback.print_exc()

def test_api_endpoint():
    """Test the API endpoint directly"""
    print(f"\n🌐 Testing API Endpoint...")
    print("=" * 40)
    
    try:
        from booking.views import TurfUnitsAPIView
        from django.test import RequestFactory
        
        # Create a mock request
        factory = RequestFactory()
        turf = Turf.objects.first()
        
        if turf:
            request = factory.get(f'/api/turf/{turf.id}/units/')
            
            # Call the API view
            view = TurfUnitsAPIView()
            response = view.get(request, turf.id)
            
            print(f"   Response status: {response.status_code}")
            print(f"   Response content: {response.content.decode()}")
            
            # Parse JSON response
            import json
            try:
                data = json.loads(response.content.decode())
                print(f"   Parsed response:")
                print(f"     Success: {data.get('success')}")
                print(f"     Turf Name: {data.get('turf_name')}")
                print(f"     Units Count: {data.get('debug_count')}")
                print(f"     Units: {data.get('units')}")
            except json.JSONDecodeError as e:
                print(f"   ❌ JSON decode error: {e}")
        else:
            print("⚠️  No turfs found in database")
            
    except Exception as e:
        print(f"❌ Error testing API endpoint: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_admin_form()
    test_api_endpoint()
    
    print("\n" + "=" * 50)
    print("Test complete!")
