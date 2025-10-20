from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from booking.models import Turf, Slot, Booking, SportCategory, MediaAsset
from tournaments.models import Tournament
from booking.models import TurfUnit

class Command(BaseCommand):
    help = 'Add sample data for testing admin dashboard'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample data...')
        
        # Create sample users if they don't exist
        if not User.objects.filter(username='admin').exists():
            admin_user = User.objects.create_user(
                username='admin',
                email='admin@example.com',
                password='admin123',
                is_staff=True,
                is_superuser=True
            )
            self.stdout.write(f'Created admin user: {admin_user.username}')
        
        if not User.objects.filter(username='owner1').exists():
            owner1 = User.objects.create_user(
                username='owner1',
                email='owner1@example.com',
                password='owner123',
                first_name='John',
                last_name='Doe'
            )
            self.stdout.write(f'Created owner user: {owner1.username}')
        
        if not User.objects.filter(username='user1').exists():
            user1 = User.objects.create_user(
                username='user1',
                email='user1@example.com',
                password='user123',
                first_name='Jane',
                last_name='Smith'
            )
            self.stdout.write(f'Created regular user: {user1.username}')
        
        # Create sample sport categories
        try:
            cricket_cat = SportCategory.objects.get(name='Cricket')
            self.stdout.write(f'Found existing category: {cricket_cat.name}')
        except SportCategory.DoesNotExist:
            cricket_cat = SportCategory.objects.create(name='Cricket')
            self.stdout.write(f'Created category: {cricket_cat.name}')
        
        try:
            football_cat = SportCategory.objects.get(name='Football')
            self.stdout.write(f'Found existing category: {football_cat.name}')
        except SportCategory.DoesNotExist:
            football_cat = SportCategory.objects.create(name='Football')
            self.stdout.write(f'Created category: {football_cat.name}')
        
        # Create sample turfs
        if not Turf.objects.filter(name='Premium Cricket Ground').exists():
            turf1 = Turf.objects.create(
                name='Premium Cricket Ground',
                owner=User.objects.get(username='owner1'),
                location='Central Park, Downtown',
                city='Mumbai',
                description='High-quality cricket ground with professional facilities',
                default_price_per_hour=1500,
                latitude=19.0760,
                longitude=72.8777
            )
            turf1.categories.add(cricket_cat)
            self.stdout.write(f'Created turf: {turf1.name}')
        
        if not Turf.objects.filter(name='Elite Football Field').exists():
            turf2 = Turf.objects.create(
                name='Elite Football Field',
                owner=User.objects.get(username='owner1'),
                location='Sports Complex, Suburb',
                city='Mumbai',
                description='Professional football field with floodlights',
                default_price_per_hour=1200,
                latitude=19.0760,
                longitude=72.8777
            )
            turf2.categories.add(football_cat)
            self.stdout.write(f'Created turf: {turf2.name}')
        
        # Create sample slots
        turfs = Turf.objects.all()
        today = timezone.now().date()
        
        for turf in turfs:
            for i in range(7):  # Create slots for next 7 days
                date = today + timedelta(days=i)
                for hour in range(8, 22):  # 8 AM to 10 PM
                    slot, created = Slot.objects.get_or_create(
                        turf=turf,
                        date=date,
                        start_time=timezone.now().replace(hour=hour, minute=0, second=0, microsecond=0).time(),
                        defaults={
                            'end_time': timezone.now().replace(hour=hour+1, minute=0, second=0, microsecond=0).time(),
                            'price': turf.default_price_per_hour,
                            'is_available': True
                        }
                    )
                    if created:
                        self.stdout.write(f'Created slot for {turf.name} on {date} at {hour}:00')
        
        # Create sample bookings
        user1 = User.objects.get(username='user1')
        slots = Slot.objects.filter(date=today)[:5]  # Book first 5 slots of today
        
        for i, slot in enumerate(slots):
            if not Booking.objects.filter(slot=slot).exists():
                booking = Booking.objects.create(
                    user=user1,
                    slot=slot,
                    status=Booking.STATUS_PAID,
                    price=slot.price,
                    created_at=timezone.now() - timedelta(hours=i)
                )
                self.stdout.write(f'Created booking: {booking.id} for {slot.turf.name}')
        
        # Create sample tournaments
        if not Tournament.objects.filter(name='Summer Cricket League').exists():
            tournament1 = Tournament.objects.create(
                name='Summer Cricket League',
                description='Annual cricket tournament for all skill levels',
                start_date=today + timedelta(days=30),
                end_date=today + timedelta(days=60),
                entry_fee=500,
                max_teams=16,
                status='upcoming'
            )
            self.stdout.write(f'Created tournament: {tournament1.name}')
        
        # Create sample units
        for turf in turfs:
            if not TurfUnit.objects.filter(turf=turf).exists():
                unit = TurfUnit.objects.create(
                    name=f'{turf.name} - Main Court',
                    turf=turf,
                    description='Primary playing area',
                    is_active=True
                )
                self.stdout.write(f'Created unit: {unit.name}')
        
        self.stdout.write(
            self.style.SUCCESS('Successfully created sample data!')
        )
        self.stdout.write('You can now login with:')
        self.stdout.write('- Admin: admin/admin123')
        self.stdout.write('- Owner: owner1/owner123')
        self.stdout.write('- User: user1/user123')
