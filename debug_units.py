#!/usr/bin/env python
"""
Debug script to check why units are not loading for a turf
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

def debug_units():
    """Debug why units are not loading"""
    print("🔍 Debugging Units Loading Issue...")
    print("=" * 50)
    
    # Get all turfs
    turfs = Turf.objects.all()
    print(f"Total turfs found: {turfs.count()}")
    
    for turf in turfs:
        print(f"\n🏟️  Turf: {turf.name} (ID: {turf.id})")
        print(f"   Location: {turf.location}")
        
        # Check units directly
        units = TurfUnit.objects.filter(turf=turf)
        print(f"   Direct TurfUnit query: {units.count()} units")
        
        # Check units through relationship
        turf_units = turf.turf_units.all()
        print(f"   Through turf.turf_units: {turf_units.count()} units")
        
        if units.exists():
            print("   Units found:")
            for unit in units:
                print(f"     - {unit.name} (ID: {unit.id}, Active: {unit.is_active})")
        else:
            print("   ❌ NO UNITS FOUND!")
            
            # Check if there are any TurfUnit objects at all
            all_units = TurfUnit.objects.all()
            print(f"   Total TurfUnit objects in database: {all_units.count()}")
            
            if all_units.exists():
                print("   Available TurfUnit objects:")
                for unit in all_units:
                    print(f"     - {unit.name} (Turf: {unit.turf.name if unit.turf else 'None'})")
    
    print("\n" + "=" * 50)
    print("Debug complete!")

if __name__ == "__main__":
    debug_units()
