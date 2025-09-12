#!/usr/bin/env python
"""
Debug script to check the exact API issue
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from booking.models import Turf, TurfUnit
from django.http import JsonResponse
from django.test import RequestFactory

def debug_api_issue():
    """Debug the exact API issue"""
    print("🔍 Debugging API Issue...")
    print("=" * 60)
    
    # Check the specific turf that's causing issues
    turf_id = 4  # LJKU turf
    
    try:
        turf = Turf.objects.get(id=turf_id)
        print(f"✅ Found turf: {turf.name} (ID: {turf.id})")
        print(f"   Location: {turf.location}")
        print(f"   Description: {turf.description}")
        
        # Check units directly
        units = TurfUnit.objects.filter(turf=turf)
        print(f"   Direct query units: {units.count()}")
        
        # Check units through relationship
        turf_units = turf.turf_units.all()
        print(f"   Relationship units: {turf_units.count()}")
        
        if units.exists():
            print("   Units found:")
            for unit in units:
                print(f"     - {unit.name} (ID: {unit.id}, Active: {unit.is_active})")
                print(f"       Turf ID: {unit.turf_id}")
                print(f"       Turf Name: {unit.turf.name if unit.turf else 'None'}")
        else:
            print("   ❌ NO UNITS FOUND!")
            
            # Check if there are any TurfUnit objects at all
            all_units = TurfUnit.objects.all()
            print(f"   Total TurfUnit objects: {all_units.count()}")
            
            if all_units.exists():
                print("   Available TurfUnit objects:")
                for unit in all_units:
                    print(f"     - {unit.name} (ID: {unit.id}) -> Turf: {unit.turf.name if unit.turf else 'None'} (ID: {unit.turf_id})")
        
        # Test the API view directly
        print(f"\n🧪 Testing API View...")
        from booking.views import TurfUnitsAPIView
        
        # Create a mock request
        factory = RequestFactory()
        request = factory.get(f'/api/turf/{turf_id}/units/')
        
        # Call the API view
        view = TurfUnitsAPIView()
        response = view.get(request, turf_id)
        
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
        
    except Turf.DoesNotExist:
        print(f"❌ Turf with ID {turf_id} not found!")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def check_all_turfs():
    """Check all turfs and their units"""
    print(f"\n🔍 Checking All Turfs...")
    print("=" * 40)
    
    turfs = Turf.objects.all().order_by('id')
    
    for turf in turfs:
        print(f"\n🏟️  {turf.name} (ID: {turf.id})")
        print(f"   Location: {turf.location}")
        
        # Check units
        units = TurfUnit.objects.filter(turf=turf)
        print(f"   Units: {units.count()}")
        
        if units.exists():
            for unit in units:
                print(f"     - {unit.name} (ID: {unit.id}, Active: {unit.is_active})")
                print(f"       Turf ID: {unit.turf_id}")
        else:
            print("     ❌ No units found!")

if __name__ == "__main__":
    debug_api_issue()
    check_all_turfs()
    
    print("\n" + "=" * 60)
    print("Debug complete!")
