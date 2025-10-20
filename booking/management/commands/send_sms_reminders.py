# booking/management/commands/send_sms_reminders.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from booking.models import Booking
from booking.sms_service import send_booking_reminder_sms
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Send SMS reminders for upcoming bookings'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours-ahead',
            type=int,
            default=24,
            help='Send reminders for bookings X hours ahead (default: 24)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be sent without actually sending SMS'
        )

    def handle(self, *args, **options):
        hours_ahead = options['hours_ahead']
        dry_run = options['dry_run']
        
        # Calculate the time range for bookings
        now = timezone.now()
        reminder_time = now + timedelta(hours=hours_ahead)
        
        # Find bookings that need reminders
        bookings = Booking.objects.filter(
            slot__date=reminder_time.date(),
            slot__start_time__hour=reminder_time.hour,
            status__in=['confirmed', 'paid']
        ).select_related('user', 'slot', 'slot__turf')
        
        self.stdout.write(f"Looking for bookings {hours_ahead} hours ahead...")
        self.stdout.write(f"Current time: {now}")
        self.stdout.write(f"Reminder time: {reminder_time}")
        self.stdout.write(f"Found {bookings.count()} bookings to remind")
        
        if dry_run:
            self.stdout.write("\n" + self.style.WARNING("DRY RUN MODE - No SMS will be sent"))
        
        success_count = 0
        error_count = 0
        
        for booking in bookings:
            try:
                # Check if user has phone number
                if not hasattr(booking.user, 'profile') or not booking.user.profile.phone:
                    self.stdout.write(
                        self.style.WARNING(f"⚠️  Skipping booking {booking.id} - No phone number for user {booking.user.username}")
                    )
                    continue
                
                if dry_run:
                    self.stdout.write(f"Would send SMS to {booking.user.username} for booking {booking.id}")
                    success_count += 1
                else:
                    # Send SMS reminder
                    success = send_booking_reminder_sms(booking)
                    if success:
                        self.stdout.write(
                            self.style.SUCCESS(f"✅ Sent SMS reminder for booking {booking.id} to {booking.user.username}")
                        )
                        success_count += 1
                    else:
                        self.stdout.write(
                            self.style.ERROR(f"❌ Failed to send SMS for booking {booking.id}")
                        )
                        error_count += 1
                        
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"❌ Error processing booking {booking.id}: {str(e)}")
                )
                error_count += 1
        
        # Summary
        self.stdout.write("\n" + "="*50)
        self.stdout.write("SMS Reminder Summary:")
        self.stdout.write("="*50)
        self.stdout.write(f"Total bookings processed: {bookings.count()}")
        self.stdout.write(f"Successful SMS: {success_count}")
        self.stdout.write(f"Failed SMS: {error_count}")
        
        if dry_run:
            self.stdout.write(self.style.WARNING("This was a dry run - no actual SMS were sent"))
