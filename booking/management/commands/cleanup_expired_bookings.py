from django.core.management.base import BaseCommand
from django.utils import timezone
from booking.models import Booking, Payment
from datetime import timedelta

class Command(BaseCommand):
    help = 'Clean up expired bookings and payments, making slots available again'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be cleaned up without actually doing it',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))
        
        # Clean up expired payments
        expired_payments = Payment.objects.filter(
            status=Payment.STATUS_PENDING,
            expires_at__lte=timezone.now()
        )
        
        payment_count = expired_payments.count()
        if payment_count > 0:
            self.stdout.write(f"Found {payment_count} expired payments")
            
            if not dry_run:
                for payment in expired_payments:
                    payment.mark_expired()
                    # Cancel related bookings
                    for booking in payment.bookings.all():
                        if booking.status == Booking.STATUS_PENDING:
                            booking.cancel_booking()
                            self.stdout.write(f"  - Cancelled booking {booking.id} for slot {booking.slot.id}")
                
                self.stdout.write(self.style.SUCCESS(f"Cleaned up {payment_count} expired payments"))
            else:
                for payment in expired_payments:
                    self.stdout.write(f"  - Would expire payment {payment.id} (Rs.{payment.amount})")
                    for booking in payment.bookings.all():
                        self.stdout.write(f"  - Would cancel booking {booking.id} for slot {booking.slot.id}")
        
        # Clean up individual expired bookings (double-check)
        expired_bookings = Booking.objects.filter(
            status=Booking.STATUS_PENDING,
            hold_expires_at__lte=timezone.now()
        )
        
        booking_count = expired_bookings.count()
        if booking_count > 0:
            self.stdout.write(f"Found {booking_count} expired bookings")
            
            if not dry_run:
                for booking in expired_bookings:
                    if booking.expire_if_needed():
                        self.stdout.write(f"  - Expired booking {booking.id} for slot {booking.slot.id}")
                
                self.stdout.write(self.style.SUCCESS(f"Cleaned up {booking_count} expired bookings"))
            else:
                for booking in expired_bookings:
                    self.stdout.write(f"  - Would expire booking {booking.id} for slot {booking.slot.id}")
        
        # Show summary
        total_cleaned = payment_count + booking_count
        if total_cleaned == 0:
            self.stdout.write(self.style.SUCCESS("No expired bookings or payments found"))
        elif dry_run:
            self.stdout.write(self.style.WARNING(f"DRY RUN: Would clean up {total_cleaned} items"))
        else:
            self.stdout.write(self.style.WARNING(f"Successfully cleaned up {total_cleaned} expired items"))
