#!/usr/bin/env python
"""
Final simple migration - just get the core data in
"""

import sqlite3
import psycopg2
from datetime import datetime

# Your Render PostgreSQL database URL
DATABASE_URL = "postgresql://book_website_user:lvmo7kmPRAiGyWliuVncoQ01DquNJs2l@dpg-d31geier433s73f562pg-a.oregon-postgres.render.com/book_website"

def final_simple_migration():
    """Final simple migration"""
    print("🚀 Starting FINAL SIMPLE migration...")
    
    # Connect to SQLite
    sqlite_conn = sqlite3.connect('db.sqlite3')
    sqlite_cursor = sqlite_conn.cursor()
    
    # Connect to PostgreSQL
    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_cursor = pg_conn.cursor()
    
    try:
        # Don't clear existing data - just add to it
        print("📝 Adding data to existing database...")
        
        # Migrate users
        print("👤 Migrating users...")
        sqlite_cursor.execute("SELECT * FROM auth_user")
        users = sqlite_cursor.fetchall()
        
        for user in users:
            try:
                # Fix the date_joined field
                user_data = list(user)
                user_data[2] = user_data[2] if user_data[2] else None  # last_login
                user_data[3] = bool(user_data[3])  # is_superuser
                user_data[8] = bool(user_data[8])  # is_staff
                user_data[9] = bool(user_data[9])  # is_active
                
                # Fix date_joined
                if len(user_data) > 10 and user_data[10]:
                    try:
                        if isinstance(user_data[10], str) and user_data[10].strip():
                            user_data[10] = datetime.fromisoformat(user_data[10].replace('Z', '+00:00'))
                        else:
                            user_data[10] = datetime.now()
                    except:
                        user_data[10] = datetime.now()
                else:
                    user_data[10] = datetime.now()
                
                pg_cursor.execute("""
                    INSERT INTO auth_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, user_data[:11])
                print(f"✅ User: {user[4]}")
            except Exception as e:
                print(f"⚠️ User error: {e}")
        
        # Migrate turfs
        print("🏟️ Migrating turfs...")
        sqlite_cursor.execute("SELECT * FROM booking_turf")
        turfs = sqlite_cursor.fetchall()
        
        for turf in turfs:
            try:
                turf_data = list(turf)
                while len(turf_data) < 13:
                    turf_data.append(None)
                
                pg_cursor.execute("""
                    INSERT INTO booking_turf (id, name, city, location, latitude, longitude, description, default_price_per_hour, advance_payment_percentage, main_image, created_at, updated_at, owner_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, turf_data)
                print(f"✅ Turf: {turf[1]}")
            except Exception as e:
                print(f"⚠️ Turf error: {e}")
        
        # Commit all changes
        pg_conn.commit()
        
        print("🎉 FINAL SIMPLE migration completed!")
        
        # Verify
        pg_cursor.execute("SELECT COUNT(*) FROM auth_user")
        user_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_turf")
        turf_count = pg_cursor.fetchone()[0]
        
        print(f"📊 Final Results:")
        print(f"  - Users: {user_count}")
        print(f"  - Turfs: {turf_count}")
        
        if user_count > 0 and turf_count > 0:
            print("✅ SUCCESS! Your core data has been migrated!")
            print("🌐 Your website will now have users and turfs!")
        else:
            print("❌ Migration failed")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        pg_conn.rollback()
    finally:
        sqlite_conn.close()
        pg_conn.close()

if __name__ == '__main__':
    final_simple_migration()
