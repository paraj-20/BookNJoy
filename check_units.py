#!/usr/bin/env python
"""
Quick script to check units in the database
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

def check_units():
    """Check units in the database"""
    print("🔍 Checking Units in Database...")
    print("=" * 50)
    
    # Check all turfs
    turfs = Turf.objects.all()
    print(f"Total turfs: {turfs.count()}")
    
    for turf in turfs:
        print(f"\n🏟️  {turf.name} (ID: {turf.id})")
        print(f"   Location: {turf.location}")
        
        # Check units
        units = TurfUnit.objects.filter(turf=turf)
        print(f"   Units: {units.count()}")
        
        if units.exists():
            for unit in units:
                print(f"     - {unit.name} (ID: {unit.id}, Active: {unit.is_active})")
        else:
            print("     ❌ No units found!")
    
    # Check all TurfUnit objects
    print(f"\n📊 Total TurfUnit objects: {TurfUnit.objects.all().count()}")
    
    # Check if there are any orphaned units
    orphaned_units = TurfUnit.objects.filter(turf__isnull=True)
    if orphaned_units.exists():
        print(f"⚠️  Orphaned units (no turf): {orphaned_units.count()}")
        for unit in orphaned_units:
            print(f"     - {unit.name} (ID: {unit.id})")
    
    print("\n" + "=" * 50)
    print("Check complete!")

if __name__ == "__main__":
    check_units()
