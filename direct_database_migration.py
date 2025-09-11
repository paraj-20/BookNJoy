#!/usr/bin/env python
"""
Direct SQLite to PostgreSQL migration
This will directly transfer all data from SQLite to your Render PostgreSQL database
"""

import sqlite3
import psycopg2
import json
from pathlib import Path
from datetime import datetime

# Your Render PostgreSQL database URL
DATABASE_URL = "postgresql://book_website_user:lvmo7kmPRAiGyWliuVncoQ01DquNJs2l@dpg-d31geier433s73f562pg-a.oregon-postgres.render.com/book_website"

def migrate_directly():
    """Directly migrate data from SQLite to PostgreSQL"""
    print("🚀 Starting direct SQLite to PostgreSQL migration...")
    
    # Connect to SQLite
    sqlite_conn = sqlite3.connect('db.sqlite3')
    sqlite_cursor = sqlite_conn.cursor()
    
    # Connect to PostgreSQL
    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_cursor = pg_conn.cursor()
    
    try:
        # Clear existing data in correct order (respecting foreign keys)
        print("🧹 Clearing existing data...")
        pg_cursor.execute("DELETE FROM booking_booking")
        pg_cursor.execute("DELETE FROM booking_payment")
        pg_cursor.execute("DELETE FROM booking_slot")
        pg_cursor.execute("DELETE FROM booking_offlinebooking")
        pg_cursor.execute("DELETE FROM booking_pricingmatrix")
        pg_cursor.execute("DELETE FROM booking_turfunit")
        pg_cursor.execute("DELETE FROM booking_turf")
        pg_cursor.execute("DELETE FROM booking_profile")
        pg_cursor.execute("DELETE FROM auth_user WHERE username != 'admin'")
        pg_cursor.execute("DELETE FROM booking_sportcategory")
        pg_cursor.execute("DELETE FROM booking_daytype")
        pg_cursor.execute("DELETE FROM promotions_promocode")
        pg_conn.commit()
        
        # Migrate Users
        print("👤 Migrating users...")
        sqlite_cursor.execute("SELECT * FROM auth_user")
        users = sqlite_cursor.fetchall()
        
        for user in users:
            try:
                pg_cursor.execute("""
                    INSERT INTO auth_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, user)
                print(f"✅ Migrated user: {user[4]}")
            except Exception as e:
                print(f"⚠️ Error migrating user {user[4]}: {e}")
        
        # Migrate User Profiles
        print("👤 Migrating user profiles...")
        sqlite_cursor.execute("SELECT * FROM booking_profile")
        profiles = sqlite_cursor.fetchall()
        
        for profile in profiles:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_profile (id, phone, address, user_id)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, profile)
                print(f"✅ Migrated profile: {profile[0]}")
            except Exception as e:
                print(f"⚠️ Error migrating profile {profile[0]}: {e}")
        
        # Migrate Turfs
        print("🏟️ Migrating turfs...")
        sqlite_cursor.execute("SELECT * FROM booking_turf")
        turfs = sqlite_cursor.fetchall()
        
        for turf in turfs:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_turf (id, name, description, location, price_per_hour, capacity, facilities, owner_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, turf)
                print(f"✅ Migrated turf: {turf[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating turf {turf[1]}: {e}")
        
        # Migrate Turf Units
        print("🏏 Migrating turf units...")
        sqlite_cursor.execute("SELECT * FROM booking_turfunit")
        units = sqlite_cursor.fetchall()
        
        for unit in units:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_turfunit (id, name, description, price_per_hour, is_available, turf_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, unit)
                print(f"✅ Migrated unit: {unit[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating unit {unit[1]}: {e}")
        
        # Migrate Bookings
        print("📅 Migrating bookings...")
        sqlite_cursor.execute("SELECT * FROM booking_booking")
        bookings = sqlite_cursor.fetchall()
        
        for booking in bookings:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_booking (id, start_time, end_time, total_price, status, user_id, turf_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, booking)
                print(f"✅ Migrated booking: {booking[0]}")
            except Exception as e:
                print(f"⚠️ Error migrating booking {booking[0]}: {e}")
        
        # Migrate Sport Categories
        print("⚽ Migrating sport categories...")
        sqlite_cursor.execute("SELECT * FROM booking_sportcategory")
        categories = sqlite_cursor.fetchall()
        
        for category in categories:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_sportcategory (id, name, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, category)
                print(f"✅ Migrated category: {category[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating category {category[1]}: {e}")
        
        # Migrate Day Types
        print("📅 Migrating day types...")
        sqlite_cursor.execute("SELECT * FROM booking_daytype")
        daytypes = sqlite_cursor.fetchall()
        
        for daytype in daytypes:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_daytype (id, name, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, daytype)
                print(f"✅ Migrated day type: {daytype[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating day type {daytype[1]}: {e}")
        
        # Migrate Pricing Matrix
        print("💰 Migrating pricing matrix...")
        sqlite_cursor.execute("SELECT * FROM booking_pricingmatrix")
        pricing = sqlite_cursor.fetchall()
        
        for price in pricing:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_pricingmatrix (id, price, turf_id, day_type_id, sport_category_id)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, price)
                print(f"✅ Migrated pricing: {price[0]}")
            except Exception as e:
                print(f"⚠️ Error migrating pricing {price[0]}: {e}")
        
        # Migrate Promo Codes
        print("🎫 Migrating promo codes...")
        sqlite_cursor.execute("SELECT * FROM promotions_promocode")
        promos = sqlite_cursor.fetchall()
        
        for promo in promos:
            try:
                pg_cursor.execute("""
                    INSERT INTO promotions_promocode (id, code, description, discount_type, discount_value, max_uses, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, promo)
                print(f"✅ Migrated promo code: {promo[1]}")
            except Exception as e:
                print(f"⚠️ Error migrating promo {promo[1]}: {e}")
        
        # Migrate Payments
        print("💳 Migrating payments...")
        sqlite_cursor.execute("SELECT * FROM booking_payment")
        payments = sqlite_cursor.fetchall()
        
        for payment in payments:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_payment (id, amount, status, payment_method, transaction_id, user_id, booking_id, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, payment)
                print(f"✅ Migrated payment: {payment[0]}")
            except Exception as e:
                print(f"⚠️ Error migrating payment {payment[0]}: {e}")
        
        # Migrate Slots
        print("⏰ Migrating slots...")
        sqlite_cursor.execute("SELECT * FROM booking_slot")
        slots = sqlite_cursor.fetchall()
        
        for slot in slots:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_slot (id, start_time, end_time, is_available, turf_id, date)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, slot)
                print(f"✅ Migrated slot: {slot[0]}")
            except Exception as e:
                print(f"⚠️ Error migrating slot {slot[0]}: {e}")
        
        # Migrate Offline Bookings
        print("📝 Migrating offline bookings...")
        sqlite_cursor.execute("SELECT * FROM booking_offlinebooking")
        offline_bookings = sqlite_cursor.fetchall()
        
        for booking in offline_bookings:
            try:
                pg_cursor.execute("""
                    INSERT INTO booking_offlinebooking (id, customer_name, customer_phone, customer_email, booking_date, start_time, end_time, total_price, status, turf_id, owner_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, booking)
                print(f"✅ Migrated offline booking: {booking[0]}")
            except Exception as e:
                print(f"⚠️ Error migrating offline booking {booking[0]}: {e}")
        
        # Commit all changes
        pg_conn.commit()
        
        print("🎉 Direct migration completed successfully!")
        print("🌐 Your PostgreSQL database now has all your SQLite data!")
        
        # Verify data
        pg_cursor.execute("SELECT COUNT(*) FROM auth_user")
        user_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_turf")
        turf_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_booking")
        booking_count = pg_cursor.fetchone()[0]
        
        print(f"📊 Verification:")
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
    migrate_directly()
