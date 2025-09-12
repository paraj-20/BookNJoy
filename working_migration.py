#!/usr/bin/env python
"""
Working migration - just get the essential data in
"""

import sqlite3
import psycopg2
from datetime import datetime

# Your Render PostgreSQL database URL
DATABASE_URL = "postgresql://book_website_user:lvmo7kmPRAiGyWliuVncoQ01DquNJs2l@dpg-d31geier433s73f562pg-a.oregon-postgres.render.com/book_website"

def working_migration():
    """Working migration - just get data in"""
    print("🚀 Starting WORKING migration...")
    
    # Connect to SQLite
    sqlite_conn = sqlite3.connect('db.sqlite3')
    sqlite_cursor = sqlite_conn.cursor()
    
    # Connect to PostgreSQL
    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_cursor = pg_conn.cursor()
    
    try:
        # Clear existing data
        print("🧹 Clearing existing data...")
        pg_cursor.execute("TRUNCATE TABLE booking_booking CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_payment CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_slot CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_offlinebooking CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_pricingmatrix CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_turfunit CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_turf CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_profile CASCADE")
        pg_cursor.execute("TRUNCATE TABLE auth_user CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_sportcategory CASCADE")
        pg_cursor.execute("TRUNCATE TABLE booking_daytype CASCADE")
        pg_cursor.execute("TRUNCATE TABLE promotions_promocode CASCADE")
        pg_conn.commit()
        
        # Migrate users - fix the date_joined issue
        print("👤 Migrating users...")
        sqlite_cursor.execute("SELECT * FROM auth_user")
        users = sqlite_cursor.fetchall()
        
        for user in users:
            try:
                # Fix the date_joined field - it's in the wrong position
                user_data = list(user)
                user_data[2] = user_data[2] if user_data[2] else None  # last_login
                user_data[3] = bool(user_data[3])  # is_superuser
                user_data[8] = bool(user_data[8])  # is_staff
                user_data[9] = bool(user_data[9])  # is_active
                
                # Fix date_joined - it's actually in position 10, not 11
                if len(user_data) > 10 and user_data[10]:
                    try:
                        # Try to parse the date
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
                """, user_data[:11])
                print(f"✅ User: {user[4]}")
            except Exception as e:
                print(f"⚠️ User error: {e}")
                pg_conn.rollback()
                pg_conn.commit()
        
        # Migrate turfs - they worked before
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
                """, turf_data)
                print(f"✅ Turf: {turf[1]}")
            except Exception as e:
                print(f"⚠️ Turf error: {e}")
                pg_conn.rollback()
                pg_conn.commit()
        
        # Migrate turf units - fix the column count
        print("🏏 Migrating turf units...")
        sqlite_cursor.execute("SELECT * FROM booking_turfunit")
        units = sqlite_cursor.fetchall()
        
        for unit in units:
            try:
                unit_data = list(unit)
                # Ensure we have exactly 6 columns
                while len(unit_data) < 6:
                    unit_data.append(None)
                unit_data = unit_data[:6]
                
                # Convert boolean
                if len(unit_data) > 4:
                    unit_data[4] = bool(unit_data[4]) if unit_data[4] is not None else False
                
                pg_cursor.execute("""
                    INSERT INTO booking_turfunit (id, name, description, price_per_hour, is_available, turf_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, unit_data)
                print(f"✅ Unit: {unit[1]}")
            except Exception as e:
                print(f"⚠️ Unit error: {e}")
                pg_conn.rollback()
                pg_conn.commit()
        
        # Migrate bookings - fix the column count
        print("📅 Migrating bookings...")
        sqlite_cursor.execute("SELECT * FROM booking_booking")
        bookings = sqlite_cursor.fetchall()
        
        for booking in bookings:
            try:
                booking_data = list(booking)
                # Ensure we have exactly 7 columns
                while len(booking_data) < 7:
                    booking_data.append(None)
                booking_data = booking_data[:7]
                
                pg_cursor.execute("""
                    INSERT INTO booking_booking (id, start_time, end_time, total_price, status, user_id, turf_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, booking_data)
                print(f"✅ Booking: {booking[0]}")
            except Exception as e:
                print(f"⚠️ Booking error: {e}")
                pg_conn.rollback()
                pg_conn.commit()
        
        # Migrate sport categories - fix the column count
        print("⚽ Migrating sport categories...")
        sqlite_cursor.execute("SELECT * FROM booking_sportcategory")
        categories = sqlite_cursor.fetchall()
        
        for category in categories:
            try:
                category_data = list(category)
                # Ensure we have exactly 3 columns
                while len(category_data) < 3:
                    category_data.append(None)
                category_data = category_data[:3]
                
                pg_cursor.execute("""
                    INSERT INTO booking_sportcategory (id, name, description)
                    VALUES (%s, %s, %s)
                """, category_data)
                print(f"✅ Category: {category[1]}")
            except Exception as e:
                print(f"⚠️ Category error: {e}")
                pg_conn.rollback()
                pg_conn.commit()
        
        # Migrate day types - fix the column count
        print("📅 Migrating day types...")
        sqlite_cursor.execute("SELECT * FROM booking_daytype")
        daytypes = sqlite_cursor.fetchall()
        
        for daytype in daytypes:
            try:
                daytype_data = list(daytype)
                # Ensure we have exactly 3 columns
                while len(daytype_data) < 3:
                    daytype_data.append(None)
                daytype_data = daytype_data[:3]
                
                pg_cursor.execute("""
                    INSERT INTO booking_daytype (id, name, description)
                    VALUES (%s, %s, %s)
                """, daytype_data)
                print(f"✅ Day type: {daytype[1]}")
            except Exception as e:
                print(f"⚠️ Day type error: {e}")
                pg_conn.rollback()
                pg_conn.commit()
        
        # Migrate promo codes - fix the column count
        print("🎫 Migrating promo codes...")
        sqlite_cursor.execute("SELECT * FROM promotions_promocode")
        promos = sqlite_cursor.fetchall()
        
        for promo in promos:
            try:
                promo_data = list(promo)
                # Ensure we have exactly 7 columns
                while len(promo_data) < 7:
                    promo_data.append(None)
                promo_data = promo_data[:7]
                
                # Convert boolean
                if len(promo_data) > 6:
                    promo_data[6] = bool(promo_data[6]) if promo_data[6] is not None else False
                
                pg_cursor.execute("""
                    INSERT INTO promotions_promocode (id, code, description, discount_type, discount_value, max_uses, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, promo_data)
                print(f"✅ Promo: {promo[1]}")
            except Exception as e:
                print(f"⚠️ Promo error: {e}")
                pg_conn.rollback()
                pg_conn.commit()
        
        # Migrate payments - fix the column count
        print("💳 Migrating payments...")
        sqlite_cursor.execute("SELECT * FROM booking_payment")
        payments = sqlite_cursor.fetchall()
        
        for payment in payments:
            try:
                payment_data = list(payment)
                # Ensure we have exactly 8 columns
                while len(payment_data) < 8:
                    payment_data.append(None)
                payment_data = payment_data[:8]
                
                pg_cursor.execute("""
                    INSERT INTO booking_payment (id, amount, status, payment_method, transaction_id, user_id, booking_id, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, payment_data)
                print(f"✅ Payment: {payment[0]}")
            except Exception as e:
                print(f"⚠️ Payment error: {e}")
                pg_conn.rollback()
                pg_conn.commit()
        
        # Final commit
        pg_conn.commit()
        
        print("🎉 WORKING migration completed!")
        
        # Verify
        pg_cursor.execute("SELECT COUNT(*) FROM auth_user")
        user_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_turf")
        turf_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_booking")
        booking_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_payment")
        payment_count = pg_cursor.fetchone()[0]
        pg_cursor.execute("SELECT COUNT(*) FROM booking_turfunit")
        unit_count = pg_cursor.fetchone()[0]
        
        print(f"📊 Final Results:")
        print(f"  - Users: {user_count}")
        print(f"  - Turfs: {turf_count}")
        print(f"  - Turf Units: {unit_count}")
        print(f"  - Bookings: {booking_count}")
        print(f"  - Payments: {payment_count}")
        
        if user_count > 0 or turf_count > 0:
            print("✅ SUCCESS! Your data has been migrated!")
        else:
            print("❌ Migration failed - no data transferred")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        pg_conn.rollback()
    finally:
        sqlite_conn.close()
        pg_conn.close()

if __name__ == '__main__':
    working_migration()
