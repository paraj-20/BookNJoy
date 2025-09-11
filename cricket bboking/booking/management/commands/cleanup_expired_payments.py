from django.core.management.base import BaseCommand
from django.utils import timezone
from booking.models import PendingPayment


class Command(BaseCommand):
    help = 'Clean up expired pending payments and free up slots'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be cleaned up without actually doing it',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        # Find all expired pending payments
        now = timezone.now()
        expired_payments = PendingPayment.objects.filter(
            is_active=True,
            expires_at__lt=now
        )
        
        count = expired_payments.count()
        
        if count == 0:
            self.stdout.write(
                self.style.SUCCESS('No expired pending payments found.')
            )
            return
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(f'DRY RUN: Would clean up {count} expired pending payments:')
            )
            for payment in expired_payments:
                self.stdout.write(f'  - Payment ID {payment.id}: {payment.user.username} - {payment.turf.name}')
                self.stdout.write(f'    Expired at: {payment.expires_at}')
                self.stdout.write(f'    Slot IDs: {payment.get_slot_ids()}')
        else:
            # Mark all expired payments as inactive
            updated_count = expired_payments.update(is_active=False)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully cleaned up {updated_count} expired pending payments.'
                )
            )
            
            # Log details for each cleaned payment
            for payment in expired_payments:
                self.stdout.write(f'  - Cleaned Payment ID {payment.id}: {payment.user.username} - {payment.turf.name}')
                self.stdout.write(f'    Released slots: {payment.get_slot_ids()}')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Cleanup complete. {count} expired payments {"would be" if dry_run else "were"} processed.'
            )
        )