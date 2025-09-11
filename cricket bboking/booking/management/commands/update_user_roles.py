from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from booking.models import Profile

class Command(BaseCommand):
    help = 'Update existing users with proper roles'

    def handle(self, *args, **options):
        self.stdout.write("=== Updating User Roles ===")
        
        # Update dvp to admin
        try:
            dvp_user = User.objects.get(username='dvp')
            dvp_profile = Profile.objects.get(user=dvp_user)
            dvp_profile.role = 'admin'
            dvp_profile.full_name = 'DVP Admin'
            dvp_profile.save()
            self.stdout.write("  ✓ Updated dvp to admin role")
        except User.DoesNotExist:
            self.stdout.write("  - dvp user not found")
        
        # Update cricket_owner to owner
        try:
            cricket_user = User.objects.get(username='cricket_owner')
            cricket_profile = Profile.objects.get(user=cricket_user)
            cricket_profile.role = 'owner'
            cricket_profile.full_name = 'Cricket Owner'
            cricket_profile.save()
            self.stdout.write("  ✓ Updated cricket_owner to owner role")
        except User.DoesNotExist:
            self.stdout.write("  - cricket_owner user not found")
        
        # Update sports_owner to owner
        try:
            sports_user = User.objects.get(username='sports_owner')
            sports_profile = Profile.objects.get(user=sports_user)
            sports_profile.role = 'owner'
            sports_profile.full_name = 'Sports Owner'
            sports_profile.save()
            self.stdout.write("  ✓ Updated sports_owner to owner role")
        except User.DoesNotExist:
            self.stdout.write("  - sports_owner user not found")
        
        # Update test_owner to owner
        try:
            test_owner_user = User.objects.get(username='test_owner')
            test_owner_profile = Profile.objects.get(user=test_owner_user)
            test_owner_profile.role = 'owner'
            test_owner_profile.full_name = 'Test Owner'
            test_owner_profile.save()
            self.stdout.write("  ✓ Updated test_owner to owner role")
        except User.DoesNotExist:
            self.stdout.write("  - test_owner user not found")
        
        self.stdout.write(self.style.SUCCESS("User roles update completed!"))
