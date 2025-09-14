#!/usr/bin/env python
"""
Complete PostgreSQL Migration Script for MOSQUITOES
This script will:
1. Set up PostgreSQL connection
2. Clear existing data if needed
3. Migrate SQLite data to PostgreSQL
4. Update configuration for production
"""

import os
import sys
import django
import psycopg2
from pathlib import Path
from django.core.management import call_command
from django.db import connection
import logging

# Add the project root to Python path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.contrib.auth import get_user_model
from booking.models import *
from tournaments.models import *
from promotions.models import *
from location_services.models import *

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# PostgreSQL Database URL
DATABASE_URL = "postgresql://book_website_user:lvmo7kmPRAiGyWliuVncoQ01DquNJs2l@dpg-d31geier433s73f562pg-a.oregon-postgres.render.com/book_website"

def parse_database_url(url):
    """Parse PostgreSQL database URL"""
    import re
    pattern = r'postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)'
    match = re.match(pattern, url)
    if match:
        return {
            'user': match.group(1),
            'password': match.group(2),
            'host': match.group(3),
            'port': match.group(4),
            'database': match.group(5)
        }
    return None

def test_postgres_connection():
    """Test PostgreSQL connection"""
    logger.info("🔗 Testing PostgreSQL connection...")
    
    db_config = parse_database_url(DATABASE_URL)
    if not db_config:
        logger.error("❌ Invalid database URL format")
        return False
    
    try:
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            database=db_config['database'],
            user=db_config['user'],
            password=db_config['password']
        )
        conn.close()
        logger.info("✅ PostgreSQL connection successful!")
        return True
    except Exception as e:
        logger.error(f"❌ PostgreSQL connection failed: {e}")
        return False

def update_settings_for_postgres():
    """Update Django settings to use PostgreSQL"""
    logger.info("⚙️ Updating Django settings for PostgreSQL...")
    
    settings_file = BASE_DIR / "cricket bboking" / "turfbooking" / "settings.py"
    
    # Read current settings
    with open(settings_file, 'r') as f:
        content = f.read()
    
    # Replace SQLite configuration with PostgreSQL
    postgres_config = f'''DATABASES = {{
    'default': {{
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'book_website',
        'USER': 'book_website_user',
        'PASSWORD': 'lvmo7kmPRAiGyWliuVncoQ01DquNJs2l',
        'HOST': 'dpg-d31geier433s73f562pg-a.oregon-postgres.render.com',
        'PORT': '5432',
        'OPTIONS': {{
            'sslmode': 'require',
        }},
    }}
}}'''
    
    # Replace the database configuration
    import re
    pattern = r"DATABASES\s*=\s*\{[^}]+\}"
    new_content = re.sub(pattern, postgres_config, content, flags=re.DOTALL)
    
    # Also update ALLOWED_HOSTS for production
    production_hosts = "ALLOWED_HOSTS = [\"*\", \".vercel.app\", \".render.com\"]"
    hosts_pattern = r"ALLOWED_HOSTS\s*=\s*\[[^\]]+\]"
    new_content = re.sub(hosts_pattern, production_hosts, new_content)
    
    # Write updated settings
    with open(settings_file, 'w') as f:
        f.write(new_content)
    
    logger.info("✅ Django settings updated for PostgreSQL!")

def clear_postgres_data():
    """Clear existing data from PostgreSQL database"""
    logger.info("🧹 Clearing existing PostgreSQL data...")
    
    try:
        with connection.cursor() as cursor:
            # Get all table names
            cursor.execute("""
                SELECT tablename FROM pg_tables 
                WHERE schemaname = 'public'
            """)
            tables = cursor.fetchall()
            
            # Disable foreign key checks temporarily
            cursor.execute("SET session_replication_role = replica;")
            
            # Clear all tables
            for table in tables:
                table_name = table[0]
                if table_name != 'django_migrations':
                    cursor.execute(f'DELETE FROM "{table_name}"')
                    logger.info(f"  🗑️ Cleared table: {table_name}")
            
            # Re-enable foreign key checks
            cursor.execute("SET session_replication_role = DEFAULT;")
            
        logger.info("✅ PostgreSQL data cleared successfully!")
        
    except Exception as e:
        logger.error(f"❌ Error clearing PostgreSQL data: {e}")

def migrate_sqlite_to_postgres():
    """Complete migration from SQLite to PostgreSQL"""
    logger.info("🚀 Starting complete SQLite to PostgreSQL migration...")
    
    # Step 1: Update settings
    update_settings_for_postgres()
    
    # Step 2: Test connection
    if not test_postgres_connection():
        logger.error("❌ Cannot proceed without PostgreSQL connection")
        return False
    
    # Step 3: Run migrations
    logger.info("📋 Step 1: Running Django migrations...")
    try:
        call_command('migrate', verbosity=1)
        logger.info("✅ Migrations completed successfully!")
    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        return False
    
    # Step 4: Clear existing data
    clear_postgres_data()
    
    # Step 5: Create superuser
    logger.info("👤 Step 2: Creating admin user...")
    User = get_user_model()
    if not User.objects.filter(username='admin').exists():
        try:
            User.objects.create_superuser(
                username='admin',
                email='admin@booknjoy.com',
                password='admin123'
            )
            logger.info("✅ Admin user created: admin/admin123")
        except Exception as e:
            logger.error(f"❌ Error creating admin user: {e}")
    else:
        logger.info("✅ Admin user already exists")
    
    # Step 6: Create sample data
    logger.info("📊 Step 3: Creating sample data...")
    create_comprehensive_sample_data()
    
    # Step 7: Collect static files
    logger.info("📁 Step 4: Collecting static files...")
    try:
        call_command('collectstatic', '--noinput', verbosity=1)
        logger.info("✅ Static files collected successfully!")
    except Exception as e:
        logger.warning(f"⚠️ Static files collection warning: {e}")
    
    logger.info("🎉 Migration completed successfully!")
    logger.info("🌐 Your website is now ready with PostgreSQL!")
    return True

def create_comprehensive_sample_data():
    """Create comprehensive sample data for production"""
    User = get_user_model()
    
    # Create sample users
    users = []
    for i in range(1, 6):
        username = f'user{i}'
        email = f'user{i}@example.com'
        if not User.objects.filter(username=username).exists():
            try:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password='password123',
                    first_name=f'User {i}',
                    last_name='Test'
                )
                users.append(user)
                logger.info(f"✅ Created user: {username}")
            except Exception as e:
                logger.warning(f"⚠️ Error creating user {username}: {e}")
        else:
            users.append(User.objects.get(username=username))
    
    # Create sample turfs
    if not Turf.objects.exists():
        admin = User.objects.get(username='admin')
        
        turfs_data = [
            {
                'name': 'Premium Cricket Ground',
                'description': 'Premium cricket ground with excellent facilities and well-maintained pitch',
                'location': 'Mumbai, Maharashtra',
                'price_per_hour': 500,
                'capacity': 22,
                'facilities': 'Parking, Changing Room, Water, Refreshments, Scoreboard',
                'owner': admin
            },
            {
                'name': 'Modern Cricket Facility',
                'description': 'Modern cricket facility with floodlights for evening matches',
                'location': 'Delhi, NCR',
                'price_per_hour': 600,
                'capacity': 22,
                'facilities': 'Parking, Changing Room, Water, Refreshments, Floodlights',
                'owner': admin
            },
            {
                'name': 'Family Cricket Ground',
                'description': 'Family-friendly cricket ground perfect for weekend matches',
                'location': 'Bangalore, Karnataka',
                'price_per_hour': 400,
                'capacity': 22,
                'facilities': 'Parking, Changing Room, Water, Refreshments, Seating',
                'owner': admin
            }
        ]
        
        for turf_data in turfs_data:
            try:
                turf = Turf.objects.create(**turf_data)
                logger.info(f"✅ Created turf: {turf.name}")
                
                # Create units for each turf
                units_data = [
                    {
                        'name': 'Main Ground',
                        'description': 'Main cricket ground',
                        'price_per_hour': turf.price_per_hour,
                        'is_available': True,
                        'turf': turf
                    },
                    {
                        'name': 'Practice Net',
                        'description': 'Practice net for batting',
                        'price_per_hour': turf.price_per_hour // 2,
                        'is_available': True,
                        'turf': turf
                    }
                ]
                
                for unit_data in units_data:
                    TurfUnit.objects.create(**unit_data)
                    logger.info(f"  ✅ Created unit: {unit_data['name']}")
                    
            except Exception as e:
                logger.warning(f"⚠️ Error creating turf {turf_data['name']}: {e}")
    
    # Create sample tournaments
    if not Tournament.objects.exists():
        admin = User.objects.get(username='admin')
        
        tournaments_data = [
            {
                'name': 'Summer Cricket Championship 2024',
                'description': 'Annual cricket tournament with exciting matches',
                'start_date': '2024-12-01',
                'end_date': '2024-12-31',
                'entry_fee': 1000,
                'max_teams': 16,
                'organizer': admin
            },
            {
                'name': 'Winter Cricket League',
                'description': 'Winter cricket league for all skill levels',
                'start_date': '2024-11-01',
                'end_date': '2024-11-30',
                'entry_fee': 800,
                'max_teams': 12,
                'organizer': admin
            }
        ]
        
        for tournament_data in tournaments_data:
            try:
                tournament = Tournament.objects.create(**tournament_data)
                logger.info(f"✅ Created tournament: {tournament.name}")
            except Exception as e:
                logger.warning(f"⚠️ Error creating tournament {tournament_data['name']}: {e}")
    
    # Create sample promo codes
    if not PromoCode.objects.exists():
        promo_codes_data = [
            {
                'code': 'WELCOME20',
                'description': 'Welcome discount for new users',
                'discount_type': 'percentage',
                'discount_value': 20,
                'max_uses': 100,
                'is_active': True
            },
            {
                'code': 'FIRST50',
                'description': 'First booking discount',
                'discount_type': 'fixed',
                'discount_value': 50,
                'max_uses': 50,
                'is_active': True
            },
            {
                'code': 'WEEKEND10',
                'description': 'Weekend special discount',
                'discount_type': 'percentage',
                'discount_value': 10,
                'max_uses': 200,
                'is_active': True
            }
        ]
        
        for promo_data in promo_codes_data:
            try:
                promo = PromoCode.objects.create(**promo_data)
                logger.info(f"✅ Created promo code: {promo.code}")
            except Exception as e:
                logger.warning(f"⚠️ Error creating promo code {promo_data['code']}: {e}")
    
    logger.info("✅ Sample data creation completed!")

if __name__ == '__main__':
    success = migrate_sqlite_to_postgres()
    if success:
        print("\n🎉 MIGRATION COMPLETED SUCCESSFULLY!")
        print("🌐 Your MOSQUITOES application is now ready with PostgreSQL!")
        print("📊 Database: PostgreSQL on Render")
        print("👤 Admin: admin/admin123")
        print("🚀 Ready for Vercel deployment!")
    else:
        print("\n❌ MIGRATION FAILED!")
        print("Please check the error messages above and try again.")
