#!/usr/bin/env python
"""
Simple data export from SQLite database
This will create sample data based on your existing database structure
"""

import sqlite3
import json
from pathlib import Path

def export_sqlite_data():
    """Export data from SQLite database"""
    print("📊 Exporting data from SQLite database...")
    
    # Connect to SQLite database
    db_path = Path("db.sqlite3")
    if not db_path.exists():
        print("❌ db.sqlite3 not found!")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print(f"📋 Found {len(tables)} tables: {[table[0] for table in tables]}")
    
    # Export data from each table
    all_data = {}
    
    for table in tables:
        table_name = table[0]
        if table_name.startswith('django_'):
            continue  # Skip Django system tables
            
        try:
            cursor.execute(f"SELECT * FROM {table_name}")
            rows = cursor.fetchall()
            
            # Get column names
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [column[1] for column in cursor.fetchall()]
            
            # Convert rows to dictionaries
            table_data = []
            for row in rows:
                row_dict = {}
                for i, value in enumerate(row):
                    if i < len(columns):
                        row_dict[columns[i]] = value
                table_data.append(row_dict)
            
            all_data[table_name] = table_data
            print(f"✅ Exported {len(table_data)} rows from {table_name}")
            
        except Exception as e:
            print(f"⚠️ Error exporting {table_name}: {e}")
    
    # Save to JSON file
    with open('sqlite_export.json', 'w') as f:
        json.dump(all_data, f, indent=2, default=str)
    
    print(f"✅ Data exported to sqlite_export.json")
    print(f"📊 Total tables exported: {len(all_data)}")
    
    conn.close()

if __name__ == '__main__':
    export_sqlite_data()
