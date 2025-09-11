from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.db import connection

class Command(BaseCommand):
    help = 'Setup production database and create initial data'

    def handle(self, *args, **options):
        self.stdout.write('Setting up production database...')
        
        try:
            # Run migrations
            self.stdout.write('Running migrations...')
            call_command('migrate', verbosity=0)
            self.stdout.write(self.style.SUCCESS('Migrations completed'))
            
            # Collect static files
            self.stdout.write('Collecting static files...')
            call_command('collectstatic', '--noinput', verbosity=0)
            self.stdout.write(self.style.SUCCESS('Static files collected'))
            
            # Create superuser if it doesn't exist
            User = get_user_model()
            if not User.objects.filter(username='admin').exists():
                self.stdout.write('Creating superuser...')
                User.objects.create_superuser(
                    username='admin',
                    email='admin@booknjoy.com',
                    password='admin123'  # Change this in production!
                )
                self.stdout.write(self.style.SUCCESS('Superuser created: admin/admin123'))
            else:
                self.stdout.write('Superuser already exists')
            
            # Test database connection
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                if result:
                    self.stdout.write(self.style.SUCCESS('Database connection successful'))
            
            self.stdout.write(self.style.SUCCESS('Production setup completed successfully!'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error during setup: {str(e)}'))
            raise
