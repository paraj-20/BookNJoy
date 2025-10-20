# booking/views_offline.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import user_passes_test
from django.contrib import messages
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.db import transaction
from django.db.models import Q, Count, Sum
from django.utils import timezone
from django.core.paginator import Paginator
from django.urls import reverse
from datetime import datetime, date
from functools import reduce
import operator
import json

from .models import Slot, OfflineBooking, Turf
from .forms_offline import OfflineBookingForm


def is_owner(user):
    """Check if user is an owner"""
    return user.is_authenticated and hasattr(user, 'profile') and user.profile.role == 'owner'


def is_admin(user):
    """Check if user is admin"""
    return user.is_authenticated and (user.is_superuser or (hasattr(user, 'profile') and user.profile.role == 'admin'))


@login_required
@user_passes_test(is_owner)
def create_offline_booking(request, slot_id):
    """Create offline booking for a slot"""
    slot = get_object_or_404(Slot, id=slot_id)
    
    # Allow any owner to create offline bookings for any turf
    # (removed restriction to allow cross-turf offline bookings)
    
    # Check if slot is available
    if slot.is_booked:
        messages.error(request, "This slot is already booked.")
        return redirect('booking:my_bookings')
    
    if request.method == 'POST':
        form = OfflineBookingForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Use slot's actual price if set, otherwise use pricing matrix
                    if slot.price and slot.price > 0:
                        slot_price = float(slot.price)
                        print(f"DEBUG: Using slot's actual price for single slot {slot.id}: Rs.{slot_price}")
                    else:
                        try:
                            from booking.models import PricingMatrix
                            correct_price = PricingMatrix.get_price_by_time_and_day(slot.unit, slot.start_time, slot.date)
                            slot_price = float(correct_price) if correct_price else 0
                            print(f"DEBUG: Using pricing matrix price for single slot {slot.id}: Rs.{slot_price}")
                        except Exception as e:
                            print(f"DEBUG: Error getting correct price for single slot {slot.id}: {e}")
                            slot_price = 0
                    
                    # Create offline booking
                    offline_booking = form.save(commit=False)
                    offline_booking.slot = slot
                    offline_booking.owner = request.user
                    offline_booking.total_amount = slot_price  # Use correct price from PricingMatrix
                    offline_booking.venue_payment = slot_price  # Use correct price from PricingMatrix
                    offline_booking.online_payment = 0
                    # Ensure email is normalized
                    offline_booking.customer_email = offline_booking.customer_email.lower().strip()
                    offline_booking.save()
                    
                    # Mark slot as booked
                    slot.is_booked = True
                    slot.save()
                    
                    # Clean up any pending payments for this slot
                    from .models import PendingPayment
                    # Use a more compatible approach for SQLite
                    pending_payments = PendingPayment.objects.filter(is_active=True)
                    for pending_payment in pending_payments:
                        if any(slot_data.get('slot_id') == slot.id for slot_data in pending_payment.selected_slots):
                            pending_payment.is_active = False
                            pending_payment.save()
                    
                    # Confirm the booking
                    offline_booking.confirm_booking()
                    
                    # Send offline booking confirmation email with PDF attachment
                    from .new_email_service import NewEmailService
                    NewEmailService.send_booking_confirmation_with_pdf(offline_booking, is_offline=True)
                    NewEmailService.send_owner_notification_with_pdf(offline_booking, is_offline=True)
                    
                    messages.success(request, f"Offline booking created successfully! Reference: {offline_booking.booking_reference}")
                    return redirect('booking:my_bookings')
                    
            except Exception as e:
                messages.error(request, f"Error creating offline booking: {str(e)}")
                return redirect('booking:my_bookings')
        else:
            print(f"DEBUG: Form validation failed: {form.errors}")
            return JsonResponse({'success': False, 'errors': form.errors})
    
    else:
        form = OfflineBookingForm()
    
    return render(request, 'booking/offline_booking_form.html', {
        'form': form,
        'slot': slot
    })


@login_required
@user_passes_test(is_owner)
def offline_booking_detail(request, booking_id):
    """View offline booking details"""
    booking = get_object_or_404(OfflineBooking, id=booking_id, owner=request.user)
    
    return render(request, 'booking/offline_booking_detail.html', {
        'booking': booking
    })


@login_required
@user_passes_test(is_owner)
def owner_offline_bookings(request):
    """Owner dashboard - offline bookings list with card system"""
    from decimal import Decimal
    
    bookings = OfflineBooking.objects.filter(owner=request.user).select_related('slot__turf', 'slot__unit').prefetch_related('slots').order_by('-created_at')
    
    # Filtering
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    
    if search_query:
        search_conditions = [
            Q(customer_name__icontains=search_query),
            Q(customer_email__icontains=search_query),
            Q(booking_reference__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        bookings = bookings.filter(search_filter)
    
    # Convert to receipt format similar to booking receipts
    offline_booking_receipts = []
    for booking in bookings:
        # Get all slots for this booking
        all_slots = booking.get_all_slots()
        
        offline_booking_receipts.append({
            'type': 'offline',
            'offline_booking': booking,
            'slots': all_slots,
            'total_amount': booking.total_amount,
            'subtotal': booking.total_amount,
            'promo_discount': Decimal('0'),
            'promo_code': '',
            'booked_on': booking.created_at,
            'status': booking.status,
            'customer_name': booking.customer_name,
            'customer_email': booking.customer_email,
            'customer_phone': booking.customer_phone,
            'booking_reference': booking.booking_reference,
            'turf': all_slots[0].turf if all_slots else None,
            'unit': all_slots[0].unit if all_slots else None,
        })
    
    # Statistics
    total_bookings = OfflineBooking.objects.filter(owner=request.user).count()
    pending_bookings = OfflineBooking.objects.filter(owner=request.user, status='pending').count()
    confirmed_bookings = OfflineBooking.objects.filter(owner=request.user, status='confirmed').count()
    cancelled_bookings = OfflineBooking.objects.filter(owner=request.user, status='cancelled').count()
    
    # Calculate total revenue
    total_revenue = OfflineBooking.objects.filter(owner=request.user, status='confirmed').aggregate(
        total=Sum('total_amount'))['total'] or Decimal('0')
    
    return render(request, 'booking/owner_offline_bookings.html', {
        'offline_booking_receipts': offline_booking_receipts,
        'status_filter': status_filter,
        'search_query': search_query,
        'total_bookings': total_bookings,
        'pending_bookings': pending_bookings,
        'confirmed_bookings': confirmed_bookings,
        'cancelled_bookings': cancelled_bookings,
        'total_revenue': total_revenue,
    })


@login_required
@user_passes_test(is_admin)
def admin_offline_bookings(request):
    """Admin dashboard - offline bookings management"""
    bookings = OfflineBooking.objects.all().order_by('-created_at')
    
    # Filtering
    status_filter = request.GET.get('status', '')
    turf_filter = request.GET.get('turf', '')
    search_query = request.GET.get('search', '')
    
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    
    if turf_filter:
        bookings = bookings.filter(slot__turf_id=turf_filter)
    
    if search_query:
        search_conditions = [
            Q(customer_name__icontains=search_query),
            Q(customer_email__icontains=search_query),
            Q(booking_reference__icontains=search_query),
            Q(slot__turf__name__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        bookings = bookings.filter(search_filter)
    
    # Pagination
    paginator = Paginator(bookings, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistics
    total_bookings = OfflineBooking.objects.count()
    pending_bookings = OfflineBooking.objects.filter(status='pending').count()
    confirmed_bookings = OfflineBooking.objects.filter(status='confirmed').count()
    cancelled_bookings = OfflineBooking.objects.filter(status='cancelled').count()
    
    # Turf filter options
    turfs = Turf.objects.all().order_by('name')
    
    return render(request, 'booking/admin_offline_bookings.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'turf_filter': turf_filter,
        'search_query': search_query,
        'total_bookings': total_bookings,
        'pending_bookings': pending_bookings,
        'confirmed_bookings': confirmed_bookings,
        'cancelled_bookings': cancelled_bookings,
        'turfs': turfs,
    })


@login_required
@user_passes_test(is_owner)
def owner_offline_booking_creation(request):
    """Owner page to create offline bookings for their turfs"""
    # Get owner's turfs
    owner_turfs = Turf.objects.filter(owner=request.user).prefetch_related('slots')
    
    # Get available slots for owner's turfs
    available_slots = Slot.objects.filter(
        turf__owner=request.user,
        is_booked=False,
        date__gte=timezone.now().date()
    ).select_related('turf', 'unit').order_by('date', 'start_time')
    
    context = {
        'owner_turfs': owner_turfs,
        'available_slots': available_slots,
    }
    
    return render(request, 'booking/owner/offline_booking_creation.html', context)


@login_required
@user_passes_test(is_owner)
def create_multiple_offline_booking(request):
    """Create offline booking for multiple slots"""
    if request.method == 'POST':
        form = OfflineBookingForm(request.POST)
        if form.is_valid():
            try:
                # Get slot IDs from session or request
                slot_ids = request.session.get('selected_slots', [])
                if not slot_ids:
                    slot_ids = request.POST.getlist('slot_ids')
                
                print(f"DEBUG: Slot IDs: {slot_ids}")
                
                if not slot_ids:
                    messages.error(request, "No slots selected for offline booking.")
                    return redirect('booking:my_bookings')
                
                # Get slots and calculate total
                slots = Slot.objects.filter(id__in=slot_ids)
                print(f"DEBUG: Found {slots.count()} slots")
                total_amount = sum(float(slot.price) if slot.price else 0 for slot in slots)
                print(f"DEBUG: Total amount: {total_amount}")
                
                with transaction.atomic():
                    # Create a single offline booking for all slots
                    if not slots:
                        messages.error(request, "No slots selected for offline booking.")
                        return redirect('booking:my_bookings')
                    
                    # Check if any slot is already booked
                    for slot in slots:
                        if slot.is_booked:
                            messages.error(request, f"Slot {slot.start_time}-{slot.end_time} is already booked.")
                            return redirect('booking:my_bookings')
                    
                    # Calculate total amount for all slots and store individual prices
                    total_amount = 0
                    slot_prices = {}
                    for slot in slots:
                        # Use slot's actual price if set, otherwise use pricing matrix
                        if slot.price and slot.price > 0:
                            slot_price = float(slot.price)
                            print(f"DEBUG: Using slot's actual price for slot {slot.id}: Rs.{slot_price}")
                        else:
                            try:
                                from booking.models import PricingMatrix
                                correct_price = PricingMatrix.get_price_by_time_and_day(slot.unit, slot.start_time, slot.date)
                                slot_price = float(correct_price) if correct_price else 0
                                print(f"DEBUG: Using pricing matrix price for slot {slot.id}: Rs.{slot_price}")
                            except Exception as e:
                                print(f"DEBUG: Error getting correct price for slot {slot.id}: {e}")
                                slot_price = 0
                        
                        total_amount += slot_price
                        slot_prices[str(slot.id)] = slot_price
                    
                    # Create single offline booking
                    offline_booking = form.save(commit=False)
                    offline_booking.owner = request.user
                    offline_booking.total_amount = total_amount
                    offline_booking.venue_payment = total_amount
                    offline_booking.online_payment = 0
                    offline_booking.customer_email = offline_booking.customer_email.lower().strip()
                    offline_booking.slot_prices = slot_prices  # Store individual slot prices
                    offline_booking.save()
                    
                    print(f"DEBUG: Created offline booking with ID: {offline_booking.id}")
                    
                    # Add all slots to the booking
                    offline_booking.slots.set(slots)
                    print(f"DEBUG: Added {slots.count()} slots to booking")
                    
                    # Mark all slots as booked
                    for slot in slots:
                        slot.is_booked = True
                        slot.save()
                    
                    print(f"DEBUG: Marked all slots as booked")
                    
                    # Clean up any pending payments for these slots
                    from .models import PendingPayment
                    # Use a more compatible approach for SQLite
                    pending_payments = PendingPayment.objects.filter(is_active=True)
                    for pending_payment in pending_payments:
                        for slot in slots:
                            if any(slot_data.get('slot_id') == slot.id for slot_data in pending_payment.selected_slots):
                                pending_payment.is_active = False
                                pending_payment.save()
                                break
                    
                    print(f"DEBUG: Cleaned up pending payments for all slots")
                    
                    # Confirm the booking
                    if offline_booking:
                        print(f"DEBUG: Confirming booking...")
                        offline_booking.confirm_booking()
                        print(f"DEBUG: Booking confirmed successfully")
                        
                        # Send offline booking confirmation email with PDF attachment
                        from .new_email_service import NewEmailService
                        NewEmailService.send_booking_confirmation_with_pdf(offline_booking, is_offline=True)
                        NewEmailService.send_owner_notification_with_pdf(offline_booking, is_offline=True)
                        
                        messages.success(request, f"Offline booking created successfully for {len(slots)} slot(s)! Reference: {offline_booking.booking_reference}")
                        return redirect('booking:my_bookings')
                    else:
                        messages.error(request, "Failed to create offline booking. Please try again.")
                        return redirect('booking:my_bookings')
                        
            except Exception as e:
                messages.error(request, f"Error creating offline booking: {str(e)}")
                return redirect('booking:my_bookings')
        else:
            messages.error(request, "Please fill in all required fields correctly.")
    else:
        form = OfflineBookingForm()
    
    # Get selected slots from session
    slot_ids = request.session.get('selected_slots', [])
    print(f"DEBUG: Slot IDs from session: {slot_ids}")
    
    slots = Slot.objects.filter(id__in=slot_ids).select_related('turf', 'unit')
    print(f"DEBUG: Found {slots.count()} slots")
    
    # Calculate total amount using PricingMatrix (same as slot booking page)
    total_amount = 0
    slots_with_prices = []
    
    for slot in slots:
        # Use slot's actual price if set, otherwise use pricing matrix
        if slot.price and slot.price > 0:
            slot_price = float(slot.price)
            print(f"DEBUG: Slot {slot.id} - Using slot's actual price: Rs.{slot_price}")
        else:
            try:
                from booking.models import PricingMatrix
                correct_price = PricingMatrix.get_price_by_time_and_day(slot.unit, slot.start_time, slot.date)
                slot_price = float(correct_price) if correct_price else 0
                print(f"DEBUG: Slot {slot.id} - Got price from PricingMatrix: Rs.{slot_price}")
            except Exception as e:
                print(f"DEBUG: Error getting price from PricingMatrix for slot {slot.id}: {e}")
                slot_price = 0
                print(f"DEBUG: Slot {slot.id} - Using fallback price: Rs.{slot_price}")
        
        total_amount += slot_price
        slots_with_prices.append({
            'slot': slot,
            'price': slot_price
        })
        
        print(f"DEBUG: Slot {slot.id} - {slot.turf.name} - {slot.start_time} to {slot.end_time} - Final Price: Rs.{slot_price}")
    
    print(f"DEBUG: Total amount calculated from PricingMatrix: Rs.{total_amount}")
    
    context = {
        'form': form,
        'slots_with_prices': slots_with_prices,
        'total_amount': total_amount,
        'slot_count': len(slots_with_prices)
    }
    
    return render(request, 'booking/offline_booking_multiple_form.html', context)

@login_required
def customer_offline_bookings(request):
    """View offline bookings - filtered by user role"""
    # Check if user has permission to view offline bookings
    is_admin_user = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'admin')
    is_owner_user = hasattr(request.user, 'profile') and request.user.profile.role == 'owner'
    
    if not (is_admin_user or is_owner_user):
        messages.error(request, "You don't have permission to view offline bookings. Only owners and admins can access this page.")
        return redirect('booking:home')
    
    # Get offline bookings based on user role
    offline_bookings = OfflineBooking.objects.none()  # Start with empty QuerySet
    error_message = ''
    
    try:
        if is_admin_user:
            # Admins can see ALL offline bookings
            offline_bookings = OfflineBooking.objects.all().select_related('owner').prefetch_related('slots__turf', 'slots__unit').order_by('-created_at')
        elif is_owner_user:
            # Owners can only see bookings for their own turfs
            owner_turfs = Turf.objects.filter(owner=request.user)
            if owner_turfs.exists():
                offline_bookings = OfflineBooking.objects.filter(
                    slots__turf__in=owner_turfs
                ).select_related('owner').prefetch_related('slots__turf', 'slots__unit').order_by('-created_at').distinct()
            else:
                # Owner has no turfs, so no bookings to show
                offline_bookings = OfflineBooking.objects.none()
                error_message = "You don't have any turfs yet. Create a turf first to see offline bookings."
        
        if not offline_bookings.exists() and not error_message:
            if is_admin_user:
                error_message = "No offline bookings found in the system."
            else:
                error_message = "No offline bookings found for your turfs. Create offline bookings for your customers."
                
    except Exception as e:
        error_message = f"Error retrieving bookings: {str(e)}"
    
    # Calculate statistics
    total_bookings = offline_bookings.count()
    confirmed_bookings = offline_bookings.filter(status='confirmed').count()
    pending_bookings = offline_bookings.filter(status='pending').count()
    cancelled_bookings = offline_bookings.filter(status='cancelled').count()
    
    return render(request, 'booking/customer_offline_bookings.html', {
        'offline_bookings': offline_bookings,
        'user_email': request.user.email if request.user.email else "",
        'error_message': error_message,
        'total_bookings': total_bookings,
        'confirmed_bookings': confirmed_bookings,
        'pending_bookings': pending_bookings,
        'cancelled_bookings': cancelled_bookings,
        'is_admin_view': is_admin_user,
        'is_owner_view': is_owner_user,
    })


@login_required
@user_passes_test(is_owner)
def confirm_offline_booking(request, booking_id):
    """Confirm an offline booking"""
    booking = get_object_or_404(OfflineBooking, id=booking_id, owner=request.user)
    
    if booking.status == 'pending':
        booking.confirm_booking()
        messages.success(request, f"Booking {booking.booking_reference} confirmed successfully!")
    else:
        messages.warning(request, "Only pending bookings can be confirmed.")
    
    return redirect('booking:owner_offline_bookings')


@login_required
@user_passes_test(is_owner)
def cancel_offline_booking(request, booking_id):
    """Cancel an offline booking"""
    booking = get_object_or_404(OfflineBooking, id=booking_id, owner=request.user)
    
    if booking.status in ['pending', 'confirmed']:
        booking.cancel_booking()
        messages.success(request, f"Booking {booking.booking_reference} cancelled successfully!")
    else:
        messages.warning(request, "This booking cannot be cancelled.")
    
    return redirect('booking:owner_offline_bookings')


def send_offline_booking_receipt(booking):
    """Send offline booking receipt via email"""
    try:
        subject = f"Offline Booking Confirmation - {booking.booking_reference}"
        
        context = {
            'booking': booking,
            'site_name': 'BookNJoy',
            'site_url': settings.SITE_URL if hasattr(settings, 'SITE_URL') else 'http://localhost:8000'
        }
        
        html_message = render_to_string('booking/emails/offline_booking_receipt.html', context)
        plain_message = render_to_string('booking/emails/offline_booking_receipt.txt', context)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.customer_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        return True
    except Exception as e:
        print(f"Error sending offline booking receipt: {e}")
        return False


@login_required
def offline_booking_receipt(request, booking_id):
    """Generate offline booking receipt PDF"""
    booking = get_object_or_404(OfflineBooking, id=booking_id)
    
    # Check if user has permission to view this booking
    if not (booking.owner == request.user or request.user.is_superuser or 
            (hasattr(request.user, 'profile') and request.user.profile.role == 'admin')):
        messages.error(request, "You don't have permission to view this booking.")
        return redirect('booking:home')
    
    return render(request, 'booking/offline_booking_receipt.html', {
        'booking': booking,
    })


@login_required
@user_passes_test(is_owner)
def owner_offline_analytics(request):
    """Owner dashboard - offline booking list and receipts"""
    # Get offline bookings for the owner
    offline_bookings = OfflineBooking.objects.filter(owner=request.user).select_related('slot__turf').order_by('-created_at')
    
    # Simple search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        from functools import reduce
        import operator
        search_conditions = [
            Q(customer_name__icontains=search_query),
            Q(customer_email__icontains=search_query),
            Q(booking_reference__icontains=search_query),
            Q(slot__turf__name__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        offline_bookings = offline_bookings.filter(search_filter)
    
    # Status filter
    status_filter = request.GET.get('status', '')
    if status_filter:
        offline_bookings = offline_bookings.filter(status=status_filter)
    
    # Pagination
    paginator = Paginator(offline_bookings, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'booking/owner_offline_analytics.html', {
        'offline_bookings': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
    })


@login_required
@user_passes_test(is_admin)
def admin_offline_analytics(request):
    """Admin dashboard - offline booking list and receipts for all turfs"""
    # Get all offline bookings
    offline_bookings = OfflineBooking.objects.all().select_related('slot__turf', 'owner').order_by('-created_at')
    
    # Simple search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        from functools import reduce
        import operator
        search_conditions = [
            Q(customer_name__icontains=search_query),
            Q(customer_email__icontains=search_query),
            Q(booking_reference__icontains=search_query),
            Q(slot__turf__name__icontains=search_query),
            Q(owner__username__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        offline_bookings = offline_bookings.filter(search_filter)
    
    # Status filter
    status_filter = request.GET.get('status', '')
    if status_filter:
        offline_bookings = offline_bookings.filter(status=status_filter)
    
    # Owner filter
    owner_filter = request.GET.get('owner', '')
    if owner_filter:
        offline_bookings = offline_bookings.filter(owner_id=owner_filter)
    
    # Pagination
    paginator = Paginator(offline_bookings, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get all owners for filter dropdown
    all_owners = User.objects.filter(profile__role='owner').select_related('profile')
    
    return render(request, 'booking/admin_offline_analytics.html', {
        'offline_bookings': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'owner_filter': owner_filter,
        'all_owners': all_owners,
    })
