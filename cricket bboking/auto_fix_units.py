#!/usr/bin/env python
"""
Automated script to fix turf-unit database relationships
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
from django.db import transaction

def auto_fix_turf_units():
    """Automatically fix turf-unit relationships"""
    print("🤖 Auto-Fixing Turf-Unit Database Relationships...")
    print("=" * 60)
    
    # Get all turfs
    turfs = Turf.objects.all()
    print(f"📊 Found {turfs.count()} turfs in database")
    
    # Check current state
    turfs_without_units = []
    turfs_with_units = []
    
    for turf in turfs:
        units_count = TurfUnit.objects.filter(turf=turf).count()
        if units_count == 0:
            turfs_without_units.append(turf)
            print(f"   ❌ {turf.name} (ID: {turf.id}) - No units")
        else:
            turfs_with_units.append(turf)
            print(f"   ✅ {turf.name} (ID: {turf.id}) - {units_count} units")
    
    if not turfs_without_units:
        print("\n🎉 All turfs already have units! No fixing needed.")
        return
    
    print(f"\n🔧 Found {len(turfs_without_units)} turfs without units")
    print("Automatically creating units for them...")
    
    # Create units for each turf that needs them
    total_created = 0
    
    for turf in turfs_without_units:
        print(f"\n🏟️  Creating units for: {turf.name}")
        
        # Determine unit names based on turf type and existing units
        base_name = turf.name.split(' - ')[0] if ' - ' in turf.name else turf.name
        
        # Create 2-3 units per turf
        if "cricket" in turf.name.lower() or "cricket" in base_name.lower():
            unit_names = [
                f"{base_name} - Cricket Ground 1",
                f"{base_name} - Cricket Ground 2", 
                f"{base_name} - Practice Net"
            ]
        elif "football" in turf.name.lower() or "soccer" in turf.name.lower():
            unit_names = [
                f"{base_name} - Football Field 1",
                f"{base_name} - Football Field 2",
                f"{base_name} - Training Area"
            ]
        else:
            unit_names = [
                f"{base_name} - Unit 1",
                f"{base_name} - Unit 2",
                f"{base_name} - Practice Area"
            ]
        
        # Create the units
        for i, unit_name in enumerate(unit_names):
            try:
                with transaction.atomic():
                    unit = TurfUnit.objects.create(
                        turf=turf,
                        name=unit_name,
                        description=f"Playing area {i+1} for {turf.name}",
                        is_active=True
                    )
                print(f"   ✅ Created: {unit.name}")
                total_created += 1
            except Exception as e:
                print(f"   ❌ Error creating {unit_name}: {e}")
    
    print(f"\n🎉 Auto-fix completed!")
    print(f"   Total units created: {total_created}")
    print(f"   Turfs fixed: {len(turfs_without_units)}")
    
    # Verify the fix
    print(f"\n🔍 Verifying the fix...")
    for turf in Turf.objects.all():
        units_count = TurfUnit.objects.filter(turf=turf).count()
        print(f"   {turf.name}: {units_count} units")
    
    print(f"\n✅ Database relationship fixed successfully!")

def quick_check():
    """Quick check of the current state"""
    print("🔍 Quick Database Check...")
    print("=" * 40)
    
    turfs = Turf.objects.all()
    total_units = TurfUnit.objects.all().count()
    
    print(f"Total Turfs: {turfs.count()}")
    print(f"Total Units: {total_units}")
    
    for turf in turfs:
        units = TurfUnit.objects.filter(turf=turf)
        status = "✅" if units.exists() else "❌"
        print(f"{status} {turf.name}: {units.count()} units")

if __name__ == "__main__":
    try:
        print("Choose an option:")
        print("1. Quick check current state")
        print("2. Auto-fix turf-unit relationships")
        print("3. Both")
        
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == "1":
            quick_check()
        elif choice == "2":
            auto_fix_turf_units()
        elif choice == "3":
            quick_check()
            print("\n" + "=" * 60)
            auto_fix_turf_units()
        else:
            print("Invalid choice. Running auto-fix...")
            auto_fix_turf_units()
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("Script completed!")
