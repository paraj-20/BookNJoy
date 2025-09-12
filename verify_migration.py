#!/usr/bin/env python
"""
Verify what data was successfully migrated to PostgreSQL
"""

import psycopg2

# Your Render PostgreSQL database URL
DATABASE_URL = "postgresql://book_website_user:lvmo7kmPRAiGyWliuVncoQ01DquNJs2l@dpg-d31geier433s73f562pg-a.oregon-postgres.render.com/book_website"

def verify_migration():
    """Check what data was successfully migrated"""
    print("🔍 Verifying migration results...")
    
    # Connect to PostgreSQL
    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_cursor = pg_conn.cursor()
    
    try:
        # Check each table
        tables_to_check = [
            ('auth_user', 'Users'),
            ('booking_turf', 'Turfs'),
            ('booking_turfunit', 'Turf Units'),
            ('booking_booking', 'Bookings'),
            ('booking_payment', 'Payments'),
            ('booking_sportcategory', 'Sport Categories'),
            ('booking_daytype', 'Day Types'),
            ('booking_pricingmatrix', 'Pricing Matrix'),
            ('promotions_promocode', 'Promo Codes'),
            ('booking_profile', 'User Profiles')
        ]
        
        print("📊 Migration Results:")
        print("=" * 50)
        
        total_records = 0
        for table, name in tables_to_check:
            try:
                pg_cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = pg_cursor.fetchone()[0]
                print(f"✅ {name}: {count} records")
                total_records += count
            except Exception as e:
                print(f"❌ {name}: Error - {e}")
        
        print("=" * 50)
        print(f"🎉 Total records migrated: {total_records}")
        
        # Check specific data
        print("\n🔍 Sample Data Check:")
        
        # Check users
        pg_cursor.execute("SELECT username, email, is_superuser FROM auth_user LIMIT 5")
        users = pg_cursor.fetchall()
        print(f"👤 Sample Users: {users}")
        
        # Check turfs
        pg_cursor.execute("SELECT name, location, price_per_hour FROM booking_turf LIMIT 3")
        turfs = pg_cursor.fetchall()
        print(f"🏟️ Sample Turfs: {turfs}")
        
        # Check bookings
        pg_cursor.execute("SELECT id, total_price, status FROM booking_booking LIMIT 5")
        bookings = pg_cursor.fetchall()
        print(f"📅 Sample Bookings: {bookings}")
        
        print("\n✅ Migration verification completed!")
        
    except Exception as e:
        print(f"❌ Error during verification: {e}")
    finally:
        pg_conn.close()

if __name__ == '__main__':
    verify_migration()
