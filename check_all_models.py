#!/usr/bin/env python
"""
Check all models in the database and their fields
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.apps import apps
from django.db import connection

def check_all_models():
    """Check all models in the database and their fields"""
    print("🔍 Checking All Models and Fields...")
    print("=" * 60)
    
    # Get all models
    all_models = apps.get_models()
    
    # Find models with similar names
    turf_unit_models = []
    for model in all_models:
        if 'turfunit' in model._meta.model_name.lower() or 'turf_unit' in model._meta.model_name.lower():
            turf_unit_models.append(model)
    
    print(f"📋 Found {len(turf_unit_models)} models with 'turfunit' in name:")
    for model in turf_unit_models:
        print(f"\n🏗️  Model: {model._meta.model_name}")
        print(f"   App: {model._meta.app_label}")
        print(f"   Table: {model._meta.db_table}")
        print(f"   Fields:")
        for field in model._meta.get_fields():
            print(f"     - {field.name}: {field.__class__.__name__}")
    
    # Check if there are any naming conflicts
    print(f"\n🔍 Checking for Naming Conflicts...")
    
    # Check if there are multiple models with the same name in different apps
    model_names = {}
    for model in all_models:
        name = model._meta.model_name
        if name not in model_names:
            model_names[name] = []
        model_names[name].append(model)
    
    conflicts = {name: models for name, models in model_names.items() if len(models) > 1}
    
    if conflicts:
        print(f"⚠️  Found naming conflicts:")
        for name, models in conflicts.items():
            print(f"   Model '{name}' exists in multiple apps:")
            for model in models:
                print(f"     - {model._meta.app_label}.{model._meta.model_name}")
    else:
        print("   ✅ No naming conflicts found")
    
    # Check database tables
    print(f"\n🗄️  Checking Database Tables...")
    with connection.cursor() as cursor:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%turf%'")
        tables = cursor.fetchall()
        
        print(f"   Tables with 'turf' in name:")
        for table in tables:
            print(f"     - {table[0]}")
            
            # Check table structure
            cursor.execute(f"PRAGMA table_info({table[0]})")
            columns = cursor.fetchall()
            print(f"       Columns:")
            for col in columns:
                print(f"         - {col[1]} ({col[2]})")

if __name__ == "__main__":
    check_all_models()
    print("\n" + "=" * 60)
    print("Check complete!")
