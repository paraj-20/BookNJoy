from django.core.management.base import BaseCommand
from django.db import transaction
from booking.models import Slot, OfflineBooking

class Command(BaseCommand):
    help = 'Fix slot booking status for existing offline bookings'

    def handle(self, *args, **options):
        """Fix slot booking status for existing offline bookings"""
        self.stdout.write('Starting to fix offline booking slot status...')
        
        fixed_count = 0
        
        with transaction.atomic():
            # Get all confirmed offline bookings
            offline_bookings = OfflineBooking.objects.filter(status=OfflineBooking.STATUS_CONFIRMED)
            
            for booking in offline_bookings:
                # Fix single slot if exists
                if booking.slot and not booking.slot.is_booked:
                    booking.slot.is_booked = True
                    booking.slot.save(update_fields=['is_booked'])
                    fixed_count += 1
                    self.stdout.write(f'Fixed slot {booking.slot.id} for offline booking {booking.booking_reference}')
                
                # Fix all slots in the many-to-many relationship
                for slot in booking.slots.all():
                    if not slot.is_booked:
                        slot.is_booked = True
                        slot.save(update_fields=['is_booked'])
                        fixed_count += 1
                        self.stdout.write(f'Fixed slot {slot.id} for offline booking {booking.booking_reference}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully fixed {fixed_count} slots for offline bookings')
        )
