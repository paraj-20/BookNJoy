#!/usr/bin/env python
"""
Simple direct migration - just insert the essential data
"""

import sqlite3
import psycopg2
from datetime import datetime

# Your Render PostgreSQL database URL
DATABASE_URL = "postgresql://book_website_user:lvmo7kmPRAiGyWliuVncoQ01DquNJs2l@dpg-d31geier433s73f562pg-a.oregon-postgres.render.com/book_website"

def simple_migration():
    """Simple migration of essential data"""
    print("🚀 Starting simple direct migration...")
    
    # Connect to SQLite
    sqlite_conn = sqlite3.connect('db.sqlite3')
    sqlite_cursor = sqlite_conn.cursor()
    
    # Connect to PostgreSQL
    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_cursor = pg_conn.cursor()
    
    try:
        # First, let's check what tables exist in PostgreSQL
        pg_cursor.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_name LIKE 'booking_%'
        """)
        pg_tables = [row[0] for row in pg_cursor.fetchall()]
        print(f"📋 Available PostgreSQL tables: {pg_tables}")
        
        # Get the structure of auth_user table
        pg_cursor.execute("""
            SELECT column_name, data_type FROM information_schema.columns 
            WHERE table_name = 'auth_user' ORDER BY ordinal_position
        """)
        user_columns = pg_cursor.fetchall()
        print(f"👤 User table columns: {user_columns}")
        
        # Get the structure of booking_turf table
        pg_cursor.execute("""
            SELECT column_name, data_type FROM information_schema.columns 
            WHERE table_name = 'booking_turf' ORDER BY ordinal_position
        """)
        turf_columns = pg_cursor.fetchall()
        print(f"🏟️ Turf table columns: {turf_columns}")
        
        # Migrate users with correct column mapping
        print("👤 Migrating users...")
        sqlite_cursor.execute("SELECT * FROM auth_user")
        users = sqlite_cursor.fetchall()
        
        for user in users:
            try:
                # Map SQLite columns to PostgreSQL columns
                pg_cursor.execute("""
                    INSERT INTO auth_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        password = EXCLUDED.password,
                        last_login = EXCLUDED.last_login,
                        is_superuser = EXCLUDED.is_superuser,
                        username = EXCLUDED.username,
                        first_name = EXCLUDED.first_name,
                        last_name = EXCLUDED.last_name,
                        email = EXCLUDED.email,
                        is_staff = EXCLUDED.is_staff,
                        is_active = EXCLUDED.is_active,
                        date_joined = EXCLUDED.date_joined
                """, user)
                print(f"✅ Migrated user: {user[4]}")
            except Exception as e:
                print(f"⚠️ Error migrating user {user[4]}: {e}")
        
        # Migrate turfs
        print("🏟️ Migrating turfs...")
        sqlite_cursor.execute("SELECT * FROM booking_turf")
        turfs = sqlite_cursor.fetchall()
        
        for turf in turfs:
            try:
                # Check what columns exist in PostgreSQL turf table
                pg_cursor.execute("""
                    INSERT INTO booking_turf (id, name, description, location, price_per_hour, capacity, facilities, owner_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description,
                        location = EXCLUDED.location,
                        price_per_hour = EXCLUDED.price_per_hour,
                        capacity = EXCLUDED.capacity,
                        facilities = EXCLUDED.facilities,
                        owner_id = EXCLUDED.owner_id
                """, turf)
                print(f"✅ Migrated turf: {turf[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating turf {turf[1]}: {e}")
        
        # Migrate turf units
        print("🏏 Migrating turf units...")
        sqlite_cursor.execute("SELECT * FROM booking_turfunit")
        units = sqlite_cursor.fetchall()
        
        for unit in units:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_turfunit (id, name, description, price_per_hour, is_available, turf_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description,
                        price_per_hour = EXCLUDED.price_per_hour,
                        is_available = EXCLUDED.is_available,
                        turf_id = EXCLUDED.turf_id
                """, unit)
                print(f"✅ Migrated unit: {unit[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating unit {unit[1]}: {e}")
        
        # Migrate bookings
        print("📅 Migrating bookings...")
        sqlite_cursor.execute("SELECT * FROM booking_booking")
        bookings = sqlite_cursor.fetchall()
        
        for booking in bookings:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_booking (id, start_time, end_time, total_price, status, user_id, turf_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        start_time = EXCLUDED.start_time,
                        end_time = EXCLUDED.end_time,
                        total_price = EXCLUDED.total_price,
                        status = EXCLUDED.status,
                        user_id = EXCLUDED.user_id,
                        turf_id = EXCLUDED.turf_id
                """, booking)
                print(f"✅ Migrated booking: {booking[0]}")
            except Exception as e:
                print(f"⚠️ Error migrating booking {booking[0]}: {e}")
        
        # Migrate sport categories
        print("⚽ Migrating sport categories...")
        sqlite_cursor.execute("SELECT * FROM booking_sportcategory")
        categories = sqlite_cursor.fetchall()
        
        for category in categories:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_sportcategory (id, name, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description
                """, category)
                print(f"✅ Migrated category: {category[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating category {category[1]}: {e}")
        
        # Migrate day types
        print("📅 Migrating day types...")
        sqlite_cursor.execute("SELECT * FROM booking_daytype")
        daytypes = sqlite_cursor.fetchall()
        
        for daytype in daytypes:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_daytype (id, name, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description
                """, daytype)
                print(f"✅ Migrated day type: {daytype[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating day type {daytype[1]}: {e}")
        
        # Migrate promo codes
        print("🎫 Migrating promo codes...")
        sqlite_cursor.execute("SELECT * FROM promotions_promocode")
        promos = sqlite_cursor.fetchall()
        
        for promo in promos:
            try:
                pg_cursor.execute("""
                    INSERT INTO promotions_promocode (id, code, description, discount_type, discount_value, max_uses, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        code = EXCLUDED.code,
                        description = EXCLUDED.description,
                        discount_type = EXCLUDED.discount_type,
                        discount_value = EXCLUDED.discount_value,
                        max_uses = EXCLUDED.max_uses,
                        is_active = EXCLUDED.is_active
                """, promo)
                print(f"✅ Migrated promo code: {promo[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating promo {promo[1]}: {e}")
        
        # Commit all changes
        pg_conn.commit()
        
        print("🎉 Simple migration completed successfully!")
        
        # Verify the migration
        pg_cursor.execute("SELECT COUNT(*) FROM auth_user")
        user_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_turf")
        turf_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_booking")
        booking_count = pg_cursor.fetchone()[0]
        
        print(f"📊 Final Results:")
        print(f"  - Users: {user_count}")
        print(f"  - Turfs: {turf_count}")
        print(f"  - Bookings: {booking_count}")
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        pg_conn.rollback()
    finally:
        sqlite_conn.close()
        pg_conn.close()

if __name__ == '__main__':
    simple_migration()
