from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from booking.models import Profile

class Command(BaseCommand):
    help = 'Check users and profiles in the database'

    def handle(self, *args, **options):
        self.stdout.write("=== Checking Users and Profiles ===")
        
        # Check User model
        users = User.objects.all()
        self.stdout.write(f"Total Users: {users.count()}")
        
        for user in users:
            self.stdout.write(f"  - {user.username} ({user.email}) - Active: {user.is_active}")
        
        # Check Profile model
        profiles = Profile.objects.all()
        self.stdout.write(f"\nTotal Profiles: {profiles.count()}")
        
        for profile in profiles:
            self.stdout.write(f"  - {profile.user.username} - Role: {profile.role} - Full Name: {profile.full_name}")
        
        # Check role distribution
        admin_count = profiles.filter(role='admin').count()
        owner_count = profiles.filter(role='owner').count()
        user_count = profiles.filter(role='user').count()
        
        self.stdout.write(f"\nRole Distribution:")
        self.stdout.write(f"  - Admin: {admin_count}")
        self.stdout.write(f"  - Owner: {owner_count}")
        self.stdout.write(f"  - User: {user_count}")
        
        self.stdout.write(self.style.SUCCESS("Check completed!"))
