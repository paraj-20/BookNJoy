from django.utils import timezone
from django.db.models import Exists, OuterRef, Q
from booking.models import Slot, Booking, OfflineBooking

def available_slots_for_unit(unit, date):
    now = timezone.now()

    # Block if: PAID, or PENDING with hold not expired
    active_booking_block = (
        Booking.objects
        .exclude(status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED])
        .filter(
            # Q() expressions FIRST, then kwargs like slot=...
            Q(status=Booking.STATUS_PAID) |
            Q(status=Booking.STATUS_PENDING, hold_expires_at__gt=now),
            slot=OuterRef("pk"),
        )
    )

    # Block if: Offline booking is confirmed
    offline_booking_block = (
        OfflineBooking.objects
        .filter(
            status=OfflineBooking.STATUS_CONFIRMED,
            slot=OuterRef("pk"),
        )
    )

    return (
        Slot.objects
        .filter(unit=unit, date=date)
        .annotate(
            is_blocked_by_booking=Exists(active_booking_block),
            is_blocked_by_offline=Exists(offline_booking_block)
        )
        .filter(
            is_blocked_by_booking=False,
            is_blocked_by_offline=False,
            is_booked=False,  # Also check the slot's is_booked field
            is_held=False  # Exclude slots blocked by owner
        )
        .order_by("start_time")
    )
