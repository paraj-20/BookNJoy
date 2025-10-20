from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from booking.models import Profile

class Command(BaseCommand):
    help = 'Create test users with different roles'

    def handle(self, *args, **options):
        self.stdout.write("=== Creating Test Users ===")
        
        # Create admin user
        admin_user, created = User.objects.get_or_create(
            username='admin_test',
            defaults={
                'email': 'admin@test.com',
                'first_name': 'Admin',
                'last_name': 'Test',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            admin_profile = Profile.objects.get(user=admin_user)
            admin_profile.role = 'admin'
            admin_profile.full_name = 'Admin Test User'
            admin_profile.save()
            self.stdout.write("  ✓ Created admin user: admin_test")
        else:
            self.stdout.write("  - Admin user already exists")
        
        # Create owner user
        owner_user, created = User.objects.get_or_create(
            username='owner_test',
            defaults={
                'email': 'owner@test.com',
                'first_name': 'Owner',
                'last_name': 'Test'
            }
        )
        if created:
            owner_user.set_password('owner123')
            owner_user.save()
            owner_profile = Profile.objects.get(user=owner_user)
            owner_profile.role = 'owner'
            owner_profile.full_name = 'Owner Test User'
            owner_profile.save()
            self.stdout.write("  ✓ Created owner user: owner_test")
        else:
            self.stdout.write("  - Owner user already exists")
        
        # Create regular user
        user_user, created = User.objects.get_or_create(
            username='user_test',
            defaults={
                'email': 'user@test.com',
                'first_name': 'Regular',
                'last_name': 'User'
            }
        )
        if created:
            user_user.set_password('user123')
            user_user.save()
            user_profile = Profile.objects.get(user=user_user)
            user_profile.role = 'user'
            user_profile.full_name = 'Regular Test User'
            user_profile.save()
            self.stdout.write("  ✓ Created regular user: user_test")
        else:
            self.stdout.write("  - Regular user already exists")
        
        self.stdout.write(self.style.SUCCESS("Test users creation completed!"))
