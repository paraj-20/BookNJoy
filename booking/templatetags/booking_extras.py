from django import template
from decimal import Decimal
import os
register = template.Library()

@register.filter(name='add_class')
def add_class(field, css):
    return field.as_widget(attrs={'class': css})

@register.filter(name='sum_total_amount')
def sum_total_amount(booking_group):
    """Calculate total amount for a group of bookings"""
    return sum(booking.total_amount for booking in booking_group)

@register.filter(name='sum_venue_payment')
def sum_venue_payment(booking_group):
    """Calculate total venue payment for a group of bookings"""
    return sum(booking.venue_payment for booking in booking_group)

@register.filter(name='sum_online_payment')
def sum_online_payment(booking_group):
    """Calculate total online payment for a group of bookings"""
    return sum(booking.online_payment for booking in booking_group)

@register.filter(name='get_slot_price')
def get_slot_price(booking, slot):
    """Get the price for a specific slot used during booking creation"""
    return booking.get_slot_price(slot)

@register.filter(name='basename')
def basename(file_path):
    """Extract just the filename from a file path"""
    if not file_path:
        return "Unknown file"
    return os.path.basename(file_path)

@register.filter(name='split')
def split(value, delimiter):
    """Split a string by delimiter and return a list"""
    if not value:
        return []
    return [item.strip() for item in value.split(delimiter) if item.strip()]
