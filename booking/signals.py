from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils import timezone
from django.core.management import call_command
from .models import Booking, PendingPayment, OfflineBooking

@receiver(post_save, sender=Booking)
def check_booking_expiry(sender, instance, created, **kwargs):
    """Check if booking needs to be expired when saved"""
    if instance.status == Booking.STATUS_PENDING and instance.hold_expires_at:
        if instance.hold_expires_at <= timezone.now():
            instance.expire_if_needed()

@receiver(post_save, sender=PendingPayment)
def check_pending_payment_expiry(sender, instance, created, **kwargs):
    """Check if pending payment needs to be expired when saved"""
    if instance.is_active and instance.expires_at:
        if instance.expires_at <= timezone.now():
            instance.mark_as_expired()

@receiver(post_save, sender=OfflineBooking)
def update_slot_status_on_offline_booking(sender, instance, created, **kwargs):
    """Update slot status when offline booking is created or confirmed"""
    if created or instance.status == OfflineBooking.STATUS_CONFIRMED:
        # Update single slot if exists
        if instance.slot:
            instance.slot.is_booked = True
            instance.slot.save(update_fields=['is_booked'])
        
        # Update all slots in the many-to-many relationship
        for slot in instance.slots.all():
            slot.is_booked = True
            slot.save(update_fields=['is_booked'])

@receiver(post_delete, sender=OfflineBooking)
def release_slots_on_offline_booking_delete(sender, instance, **kwargs):
    """Release slots when offline booking is deleted"""
    # Release single slot if exists
    if instance.slot:
        instance.slot.is_booked = False
        instance.slot.save(update_fields=['is_booked'])
    
    # Release all slots in the many-to-many relationship
    for slot in instance.slots.all():
        slot.is_booked = False
        slot.save(update_fields=['is_booked'])
