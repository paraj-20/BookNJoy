from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from booking.models import Booking
from booking.email_service import EmailService
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Send booking reminders 24 hours before scheduled bookings'

    def handle(self, *args, **options):
        self.stdout.write('Starting to send booking reminders...')
        
        # Get bookings that are scheduled for tomorrow
        tomorrow = timezone.now().date() + timedelta(days=1)
        
        # Get all confirmed/paid bookings for tomorrow
        tomorrow_bookings = Booking.objects.filter(
            slot__date=tomorrow,
            status__in=[Booking.STATUS_PAID, Booking.STATUS_CONFIRMED]
        ).select_related('user', 'slot', 'slot__turf')
        
        self.stdout.write(f'Found {tomorrow_bookings.count()} bookings for tomorrow')
        
        success_count = 0
        error_count = 0
        
        for booking in tomorrow_bookings:
            try:
                # Send reminder email
                if EmailService.send_booking_reminder(booking):
                    success_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Reminder sent successfully for booking {booking.id} - {booking.user.email}'
                        )
                    )
                else:
                    error_count += 1
                    self.stdout.write(
                        self.style.WARNING(
                            f'Failed to send reminder for booking {booking.id} - {booking.user.email}'
                        )
                    )
                    
            except Exception as e:
                error_count += 1
                logger.error(f'Error sending reminder for booking {booking.id}: {str(e)}')
                self.stdout.write(
                    self.style.ERROR(
                        f'Error sending reminder for booking {booking.id}: {str(e)}'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Reminder sending completed. Success: {success_count}, Errors: {error_count}'
            )
        )
