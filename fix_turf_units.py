#!/usr/bin/env python
"""
Script to fix the database relationship between turfs and units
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

def fix_turf_units_relationship():
    """Fix the relationship between turfs and units"""
    print("🔧 Fixing Turf-Unit Database Relationships...")
    print("=" * 60)
    
    # Check current state
    turfs = Turf.objects.all()
    all_units = TurfUnit.objects.all()
    
    print(f"📊 Current Database State:")
    print(f"   Total Turfs: {turfs.count()}")
    print(f"   Total TurfUnits: {all_units.count()}")
    
    # Check for orphaned units (units without turf)
    orphaned_units = TurfUnit.objects.filter(turf__isnull=True)
    print(f"   Orphaned Units (no turf): {orphaned_units.count()}")
    
    if orphaned_units.exists():
        print("\n🔍 Orphaned Units Found:")
        for unit in orphaned_units:
            print(f"   - {unit.name} (ID: {unit.id})")
    
    # Check each turf
    print(f"\n🏟️  Checking Each Turf:")
    for turf in turfs:
        print(f"\n   Turf: {turf.name} (ID: {turf.id})")
        print(f"   Location: {turf.location}")
        
        # Check units through relationship
        turf_units = turf.turf_units.all()
        print(f"   Units through relationship: {turf_units.count()}")
        
        # Check units through direct query
        direct_units = TurfUnit.objects.filter(turf=turf)
        print(f"   Units through direct query: {direct_units.count()}")
        
        if direct_units.exists():
            print(f"   Units found:")
            for unit in direct_units:
                print(f"     - {unit.name} (ID: {unit.id}, Active: {unit.is_active})")
        else:
            print(f"   ❌ No units found!")
    
    # Ask user what to do
    print(f"\n" + "=" * 60)
    print("🔧 What would you like to do?")
    print("1. Show detailed database analysis")
    print("2. Fix orphaned units by linking them to turfs")
    print("3. Create sample units for turfs that have none")
    print("4. Exit")
    
    choice = input("\nEnter your choice (1-4): ").strip()
    
    if choice == "1":
        show_detailed_analysis()
    elif choice == "2":
        fix_orphaned_units()
    elif choice == "3":
        create_sample_units()
    elif choice == "4":
        print("Exiting...")
        return
    else:
        print("Invalid choice. Exiting...")

def show_detailed_analysis():
    """Show detailed database analysis"""
    print("\n🔍 Detailed Database Analysis...")
    print("=" * 50)
    
    # Check database constraints
    print("📋 Database Constraints Check:")
    
    # Check if there are any units with invalid turf references
    invalid_units = TurfUnit.objects.filter(turf__isnull=False).exclude(turf__in=Turf.objects.all())
    if invalid_units.exists():
        print(f"   ⚠️  Units with invalid turf references: {invalid_units.count()}")
        for unit in invalid_units:
            print(f"     - {unit.name} (ID: {unit.id}) -> Turf ID: {unit.turf_id}")
    else:
        print("   ✅ All units have valid turf references")
    
    # Check for duplicate unit names within same turf
    print("\n📋 Duplicate Unit Names Check:")
    for turf in Turf.objects.all():
        units = TurfUnit.objects.filter(turf=turf)
        unit_names = [unit.name for unit in units]
        duplicates = [name for name in set(unit_names) if unit_names.count(name) > 1]
        if duplicates:
            print(f"   ⚠️  Turf '{turf.name}' has duplicate unit names: {duplicates}")
        else:
            print(f"   ✅ Turf '{turf.name}' has no duplicate unit names")

def fix_orphaned_units():
    """Fix orphaned units by linking them to turfs"""
    print("\n🔧 Fixing Orphaned Units...")
    print("=" * 50)
    
    orphaned_units = TurfUnit.objects.filter(turf__isnull=True)
    
    if not orphaned_units.exists():
        print("✅ No orphaned units found!")
        return
    
    print(f"Found {orphaned_units.count()} orphaned units:")
    for unit in orphaned_units:
        print(f"   - {unit.name} (ID: {unit.id})")
    
    # Show available turfs
    turfs = Turf.objects.all()
    print(f"\nAvailable turfs:")
    for turf in turfs:
        print(f"   {turf.id}: {turf.name} - {turf.location}")
    
    # Ask user to assign units to turfs
    print(f"\n🔧 Assign orphaned units to turfs:")
    
    for unit in orphaned_units:
        print(f"\nUnit: {unit.name} (ID: {unit.id})")
        print("Available turfs:")
        for turf in turfs:
            print(f"   {turf.id}: {turf.name}")
        
        while True:
            try:
                turf_id = input(f"Enter turf ID for '{unit.name}' (or 'skip' to skip): ").strip()
                if turf_id.lower() == 'skip':
                    print(f"   Skipping {unit.name}")
                    break
                
                turf_id = int(turf_id)
                turf = Turf.objects.get(id=turf_id)
                
                # Update the unit
                with transaction.atomic():
                    unit.turf = turf
                    unit.save()
                
                print(f"   ✅ Linked '{unit.name}' to '{turf.name}'")
                break
                
            except (ValueError, Turf.DoesNotExist):
                print("   ❌ Invalid turf ID. Please try again.")
            except Exception as e:
                print(f"   ❌ Error: {e}")

def create_sample_units():
    """Create sample units for turfs that have none"""
    print("\n🏗️  Creating Sample Units...")
    print("=" * 50)
    
    turfs_without_units = []
    
    for turf in Turf.objects.all():
        units_count = TurfUnit.objects.filter(turf=turf).count()
        if units_count == 0:
            turfs_without_units.append(turf)
            print(f"   ❌ {turf.name} (ID: {turf.id}) - No units")
        else:
            print(f"   ✅ {turf.name} (ID: {turf.id}) - {units_count} units")
    
    if not turfs_without_units:
        print("\n✅ All turfs have units!")
        return
    
    print(f"\n🔧 Creating sample units for {len(turfs_without_units)} turfs...")
    
    for turf in turfs_without_units:
        print(f"\n🏟️  Creating units for: {turf.name}")
        
        # Create sample units based on turf type
        if "cricket" in turf.name.lower():
            sample_units = [
                ("Cricket Ground 1", "5v5 cricket ground with floodlights"),
                ("Cricket Ground 2", "5v5 cricket ground with floodlights"),
                ("Practice Net", "Individual practice net")
            ]
        elif "football" in turf.name.lower() or "soccer" in turf.name.lower():
            sample_units = [
                ("Football Field 1", "5v5 football field"),
                ("Football Field 2", "5v5 football field"),
                ("Training Area", "Individual training area")
            ]
        else:
            sample_units = [
                ("Unit 1", "Main playing area"),
                ("Unit 2", "Secondary playing area"),
                ("Practice Area", "Individual practice area")
            ]
        
        for unit_name, description in sample_units:
            try:
                with transaction.atomic():
                    unit = TurfUnit.objects.create(
                        turf=turf,
                        name=unit_name,
                        description=description,
                        is_active=True
                    )
                print(f"   ✅ Created: {unit.name}")
            except Exception as e:
                print(f"   ❌ Error creating {unit_name}: {e}")
    
    print(f"\n🎉 Sample units created!")

if __name__ == "__main__":
    try:
        fix_turf_units_relationship()
    except KeyboardInterrupt:
        print("\n\n⚠️  Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("Script completed!")
