from django.core.management.base import BaseCommand
from django.utils import timezone
from booking.models import Booking, PendingPayment
from datetime import timedelta

class Command(BaseCommand):
    help = 'Automatically expire bookings and pending payments that have passed their expiry time'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be expired without actually doing it',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        now = timezone.now()
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))
        
        # Expire pending payments
        expired_pending_payments = PendingPayment.objects.filter(
            is_active=True,
            expires_at__lte=now
        )
        
        pending_count = expired_pending_payments.count()
        if pending_count > 0:
            self.stdout.write(f"Found {pending_count} expired pending payments")
            
            if not dry_run:
                expired_pending_payments.update(is_active=False)
                self.stdout.write(self.style.SUCCESS(f"Expired {pending_count} pending payments"))
            else:
                for payment in expired_pending_payments:
                    self.stdout.write(f"  - Would expire pending payment {payment.id} for {payment.turf.name}")
        
        # Expire bookings with expired hold times
        expired_bookings = Booking.objects.filter(
            status=Booking.STATUS_PENDING,
            hold_expires_at__lte=now
        )
        
        booking_count = expired_bookings.count()
        if booking_count > 0:
            self.stdout.write(f"Found {booking_count} expired bookings")
            
            if not dry_run:
                for booking in expired_bookings:
                    if booking.expire_if_needed():
                        self.stdout.write(f"  - Expired booking {booking.id} for {booking.slot.turf.name}")
                
                self.stdout.write(self.style.SUCCESS(f"Expired {booking_count} bookings"))
            else:
                for booking in expired_bookings:
                    self.stdout.write(f"  - Would expire booking {booking.id} for {booking.slot.turf.name}")
        
        # Show summary
        total_expired = pending_count + booking_count
        if total_expired == 0:
            self.stdout.write(self.style.SUCCESS("No expired bookings or payments found"))
        elif dry_run:
            self.stdout.write(self.style.WARNING(f"DRY RUN: Would expire {total_expired} items"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Successfully expired {total_expired} items"))
