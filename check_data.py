#!/usr/bin/env python
"""
Check what data is actually in the PostgreSQL database
"""

import psycopg2

# Your Render PostgreSQL database URL
DATABASE_URL = "postgresql://book_website_user:lvmo7kmPRAiGyWliuVncoQ01DquNJs2l@dpg-d31geier433s73f562pg-a.oregon-postgres.render.com/book_website"

def check_data():
    """Check what data is actually in the database"""
    print("🔍 Checking actual data in PostgreSQL...")
    
    # Connect to PostgreSQL
    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_cursor = pg_conn.cursor()
    
    try:
        # Check users
        pg_cursor.execute("SELECT COUNT(*) FROM auth_user")
        user_count = pg_cursor.fetchone()[0]
        print(f"👤 Users: {user_count}")
        
        if user_count > 0:
            pg_cursor.execute("SELECT username, email FROM auth_user LIMIT 5")
            users = pg_cursor.fetchall()
            print(f"   Sample users: {users}")
        
        # Check turfs
        pg_cursor.execute("SELECT COUNT(*) FROM booking_turf")
        turf_count = pg_cursor.fetchone()[0]
        print(f"🏟️ Turfs: {turf_count}")
        
        if turf_count > 0:
            pg_cursor.execute("SELECT name, location FROM booking_turf LIMIT 3")
            turfs = pg_cursor.fetchall()
            print(f"   Sample turfs: {turfs}")
        
        # Check bookings
        pg_cursor.execute("SELECT COUNT(*) FROM booking_booking")
        booking_count = pg_cursor.fetchone()[0]
        print(f"📅 Bookings: {booking_count}")
        
        # Check turf units
        pg_cursor.execute("SELECT COUNT(*) FROM booking_turfunit")
        unit_count = pg_cursor.fetchone()[0]
        print(f"🏏 Turf Units: {unit_count}")
        
        # Check payments
        pg_cursor.execute("SELECT COUNT(*) FROM booking_payment")
        payment_count = pg_cursor.fetchone()[0]
        print(f"💳 Payments: {payment_count}")
        
        print(f"\n✅ SUCCESS! You have {user_count} users and {turf_count} turfs in your database!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        pg_conn.close()

if __name__ == '__main__':
    check_data()
