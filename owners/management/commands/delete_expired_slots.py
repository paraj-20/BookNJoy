"""
Management command to delete expired slots.
A slot is considered expired if:
- The date is in the past, OR
- The date is today but the start time is in the past (slot has already started/passed)

Usage:
    python manage.py delete_expired_slots
    python manage.py delete_expired_slots --owner-id <owner_id>  # For specific owner
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import Slot
from owners.models import Owner


class Command(BaseCommand):
    help = 'Delete expired slots (past dates or past times for today)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--owner-id',
            type=int,
            help='Delete expired slots for a specific owner only',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )

    def handle(self, *args, **options):
        owner_id = options.get('owner_id')
        dry_run = options.get('dry_run', False)
        
        now = timezone.now()
        today = now.date()
        current_time = now.time()
        
        # Build query
        if owner_id:
            try:
                owner = Owner.objects.get(id=owner_id)
                slots_query = Slot.objects.filter(owner=owner)
                self.stdout.write(f'Checking expired slots for owner: {owner.business_name}')
            except Owner.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Owner with ID {owner_id} not found.'))
                return
        else:
            slots_query = Slot.objects.all()
            self.stdout.write('Checking expired slots for all owners...')
        
        expired_slots = []
        
        # Get all slots
        all_slots = slots_query.select_related('owner', 'turf', 'unit')
        
        for slot in all_slots:
            is_expired = False
            
            # Check if date is in the past
            if slot.date < today:
                is_expired = True
                reason = f"Date {slot.date} is in the past"
            # Check if date is today but start time is in the past
            elif slot.date == today:
                # If start time is less than current time, the slot has already started/passed
                if slot.start_time < current_time:
                    is_expired = True
                    reason = f"Start time {slot.start_time} is in the past (current time: {current_time})"
            
            if is_expired:
                expired_slots.append((slot, reason))
        
        if not expired_slots:
            self.stdout.write(self.style.SUCCESS('No expired slots found.'))
            return
        
        self.stdout.write(f'\nFound {len(expired_slots)} expired slot(s):')
        for slot, reason in expired_slots:
            self.stdout.write(
                f'  - Slot ID {slot.id}: {slot.turf.name} - {slot.date} {slot.start_time} ({reason})'
            )
        
        if dry_run:
            self.stdout.write(self.style.WARNING('\nDry run mode - no slots were deleted.'))
            return
        
        # Delete expired slots
        slot_ids = [slot.id for slot, _ in expired_slots]
        deleted_count = Slot.objects.filter(id__in=slot_ids).delete()[0]
        
        self.stdout.write(
            self.style.SUCCESS(f'\nSuccessfully deleted {deleted_count} expired slot(s).')
        )

