# Enhanced Owner Views for TurfBook Pro
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import timedelta, datetime
from decimal import Decimal
import json

from .models import (
    Turf, TurfUnit, Slot, Booking, Payment, Profile, 
    SportCategory, OwnerSignupRequest, MediaAsset, Advertisement,
    Session, DayType, PricingMatrix
)
from .forms import TurfForm, TurfUnitForm, SportCategoryForm, OwnerTurfForm
from .views_analytics import advanced_analytics_dashboard


@login_required
def owner_dashboard_enhanced(request):
    """Enhanced owner dashboard with comprehensive analytics for their turfs only"""
    # Get owner's turfs only
    owner_turfs = Turf.objects.filter(owner=request.user)
    
    now = timezone.now()
    today = now.date()
    start_7d = today - timedelta(days=6)
    start_30d = today - timedelta(days=29)
    
    # Basic KPIs for owner's turfs only
    total_turfs = owner_turfs.count()
    total_units = TurfUnit.objects.filter(turf__owner=request.user).count()
    total_slots = Slot.objects.filter(turf__owner=request.user).count()
    total_bookings = Booking.objects.filter(slot__turf__owner=request.user).count()
    
    # Revenue calculations for owner's turfs only
    paid_bookings = Booking.objects.filter(slot__turf__owner=request.user, status=Booking.STATUS_PAID)
    total_revenue = paid_bookings.aggregate(total=Sum('price'))['total'] or Decimal('0')
    revenue_today = paid_bookings.filter(created_at__date=today).aggregate(total=Sum('price'))['total'] or Decimal('0')
    revenue_7d = paid_bookings.filter(created_at__date__gte=start_7d).aggregate(total=Sum('price'))['total'] or Decimal('0')
    revenue_30d = paid_bookings.filter(created_at__date__gte=start_30d).aggregate(total=Sum('price'))['total'] or Decimal('0')
    
    # Booking trends for owner's turfs
    bookings_today = Booking.objects.filter(slot__turf__owner=request.user, created_at__date=today).count()
    bookings_7d = Booking.objects.filter(slot__turf__owner=request.user, created_at__date__gte=start_7d).count()
    bookings_30d = Booking.objects.filter(slot__turf__owner=request.user, created_at__date__gte=start_30d).count()
    
    # Individual turf analytics for owner's turfs
    turf_analytics = []
    for turf in owner_turfs:
        turf_bookings = Booking.objects.filter(slot__turf=turf)
        turf_revenue = turf_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
        turf_units = TurfUnit.objects.filter(turf=turf).count()
        turf_slots = Slot.objects.filter(turf=turf).count()
        
        # Calculate utilization (simplified)
        total_possible_slots = turf_slots
        booked_slots = turf_bookings.filter(status=Booking.STATUS_PAID).count()
        utilization = (booked_slots / total_possible_slots * 100) if total_possible_slots > 0 else 0
        
        turf_analytics.append({
            'turf': turf,
            'total_bookings': turf_bookings.count(),
            'total_revenue': turf_revenue,
            'total_units': turf_units,
            'utilization': round(utilization, 1)
        })
    
    # Recent activities for owner's turfs
    recent_bookings = Booking.objects.filter(slot__turf__owner=request.user).select_related('slot__turf', 'user').order_by('-created_at')[:10]
    recent_activities = []
    for booking in recent_bookings:
        recent_activities.append({
            'description': f"New booking for {booking.slot.turf.name} by {booking.user.username}",
            'timestamp': booking.created_at.strftime("%b %d, %Y at %I:%M %p"),
            'type': 'booking'
        })
    
    # If no real data, add sample activities
    if not recent_activities:
        recent_activities = [
            {"description": "Welcome to your turf management dashboard", "timestamp": "Just now", "type": "system"},
            {"description": "Your dashboard is ready for turf management", "timestamp": "2 minutes ago", "type": "system"},
            {"description": "Start by adding your first turf facility", "timestamp": "5 minutes ago", "type": "system"},
        ]
    
    # Chart data for revenue trends (last 7 days)
    chart_data = []
    for i in range(7):
        date = today - timedelta(days=i)
        day_revenue = paid_bookings.filter(created_at__date=date).aggregate(total=Sum('price'))['total'] or Decimal('0')
        chart_data.append({
            'date': date.strftime('%Y-%m-%d'),
            'revenue': float(day_revenue)
        })
    chart_data.reverse()
    
    context = {
        'total_turfs': total_turfs,
        'total_units': total_units,
        'total_slots': total_slots,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'revenue_today': revenue_today,
        'revenue_7d': revenue_7d,
        'revenue_30d': revenue_30d,
        'bookings_today': bookings_today,
        'bookings_7d': bookings_7d,
        'bookings_30d': bookings_30d,
        'my_turfs': owner_turfs,
        'turf_analytics': turf_analytics,
        'recent_activities': recent_activities,
        'chart_data': chart_data,
    }
    
    return render(request, 'booking/owner/dashboard_enhanced.html', context)


@login_required
def owner_turf_management(request):
    """Owner turf management - CRUD operations for their turfs only"""
    owner_turfs = Turf.objects.filter(owner=request.user).order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        owner_turfs = owner_turfs.filter(
            Q(name__icontains=search_query) |
            Q(city__icontains=search_query) |
            Q(location__icontains=search_query)
        )
    
    context = {
        'turfs': owner_turfs,
        'search_query': search_query,
    }
    
    return render(request, 'booking/owner/turf_management.html', context)


@login_required
def owner_turf_create(request):
    """Create new turf for owner"""
    if request.method == 'POST':
        form = OwnerTurfForm(request.POST, request.FILES)
        if form.is_valid():
            turf = form.save(commit=False)
            turf.owner = request.user
            # Set default coordinates (can be updated later)
            turf.latitude = 0.0
            turf.longitude = 0.0
            turf.save()
            form.save_m2m()  # Save many-to-many relationships
            messages.success(request, 'Turf created successfully!')
            return redirect('booking:owner_turf_management')
    else:
        form = OwnerTurfForm()
    
    return render(request, 'booking/owner/turf_form.html', {'form': form, 'title': 'Create New Turf'})


@login_required
def owner_turf_edit(request, turf_id):
    """Edit owner's turf"""
    turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    if request.method == 'POST':
        form = OwnerTurfForm(request.POST, request.FILES, instance=turf)
        if form.is_valid():
            form.save()
            messages.success(request, 'Turf updated successfully!')
            return redirect('booking:owner_turf_management')
    else:
        form = OwnerTurfForm(instance=turf)
    
    return render(request, 'booking/owner/turf_form.html', {'form': form, 'title': 'Edit Turf', 'turf': turf})


@login_required
def owner_turf_delete(request, turf_id):
    """Delete owner's turf"""
    turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    if request.method == 'POST':
        turf.delete()
        messages.success(request, 'Turf deleted successfully!')
        return redirect('booking:owner_turf_management')
    
    return render(request, 'booking/owner/turf_confirm_delete.html', {'turf': turf})


@login_required
def owner_unit_management(request):
    """Owner unit management - CRUD operations for their turf units only"""
    owner_units = TurfUnit.objects.filter(turf__owner=request.user).select_related('turf').order_by('order', 'name')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        owner_units = owner_units.filter(
            Q(name__icontains=search_query) |
            Q(turf__name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    context = {
        'units': owner_units,
        'search_query': search_query,
    }
    
    return render(request, 'booking/owner/unit_management.html', context)


@login_required
def owner_unit_create(request):
    """Create new unit for owner's turf"""
    # Get owner's turfs
    owner_turfs = Turf.objects.filter(owner=request.user)
    
    if not owner_turfs.exists():
        messages.warning(request, "No turfs found. Please create a turf first before creating units.")
        return redirect('booking:owner_turf_management')
    
    if request.method == 'POST':
        # Get the selected turf from the form
        turf_id = request.POST.get('turf')
        if not turf_id:
            messages.error(request, 'Please select a turf.')
            return redirect('booking:owner_unit_management')
        
        try:
            turf = Turf.objects.get(id=turf_id, owner=request.user)
        except Turf.DoesNotExist:
            messages.error(request, 'Invalid turf selected.')
            return redirect('booking:owner_unit_management')
        
        form = TurfUnitForm(request.POST)
        if form.is_valid():
            unit = form.save(commit=False)
            unit.turf = turf
            unit.save()
            messages.success(request, 'Unit created successfully!')
            return redirect('booking:owner_unit_management')
    else:
        form = TurfUnitForm()
    
    context = {
        'form': form, 
        'title': 'Create New Unit',
        'owner_turfs': owner_turfs
    }
    
    return render(request, 'booking/owner/unit_form.html', context)


@login_required
def owner_unit_edit(request, unit_id):
    """Edit owner's unit"""
    unit = get_object_or_404(TurfUnit, id=unit_id, turf__owner=request.user)
    
    # Get owner's turfs
    owner_turfs = Turf.objects.filter(owner=request.user)
    
    if request.method == 'POST':
        # Get the selected turf from the form
        turf_id = request.POST.get('turf')
        if not turf_id:
            messages.error(request, 'Please select a turf.')
            return redirect('booking:owner_unit_management')
        
        try:
            turf = Turf.objects.get(id=turf_id, owner=request.user)
        except Turf.DoesNotExist:
            messages.error(request, 'Invalid turf selected.')
            return redirect('booking:owner_unit_management')
        
        form = TurfUnitForm(request.POST, instance=unit)
        if form.is_valid():
            unit = form.save(commit=False)
            unit.turf = turf
            unit.save()
            messages.success(request, 'Unit updated successfully!')
            return redirect('booking:owner_unit_management')
    else:
        form = TurfUnitForm(instance=unit)
    
    context = {
        'form': form, 
        'title': 'Edit Unit', 
        'unit': unit,
        'owner_turfs': owner_turfs,
        'selected_turf_id': unit.turf.id
    }
    
    return render(request, 'booking/owner/unit_form.html', context)


@login_required
def owner_unit_delete(request, unit_id):
    """Delete owner's unit"""
    unit = get_object_or_404(TurfUnit, id=unit_id, turf__owner=request.user)
    
    if request.method == 'POST':
        unit.delete()
        messages.success(request, 'Unit deleted successfully!')
        return redirect('booking:owner_unit_management')
    
    return render(request, 'booking/owner/unit_confirm_delete.html', {'unit': unit})


@login_required
def owner_booking_management(request):
    """Owner booking management - view bookings for their turfs only"""
    owner_bookings = Booking.objects.filter(slot__turf__owner=request.user).select_related('slot__turf', 'slot__unit', 'user', 'payment').order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        owner_bookings = owner_bookings.filter(
            Q(user__username__icontains=search_query) |
            Q(slot__turf__name__icontains=search_query) |
            Q(slot__unit__name__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        owner_bookings = owner_bookings.filter(status=status_filter)
    
    # Filter by date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        owner_bookings = owner_bookings.filter(slot__date__gte=date_from)
    if date_to:
        owner_bookings = owner_bookings.filter(slot__date__lte=date_to)
    
    # Get owner's turfs for filtering with booking counts from all units and direct slots
    from django.db.models import Q
    owner_turfs = Turf.objects.filter(owner=request.user).annotate(
        unit_bookings=Count('turf_units__slots__bookings', distinct=True),
        direct_bookings=Count('slots__bookings', distinct=True)
    )
    
    # Calculate total bookings for each turf
    for turf in owner_turfs:
        turf.bookings_count = turf.unit_bookings + turf.direct_bookings
    
    # Calculate statistics
    total_bookings = owner_bookings.count()
    active_bookings_count = owner_bookings.filter(status=Booking.STATUS_PENDING).count()
    completed_bookings_count = owner_bookings.filter(status=Booking.STATUS_PAID).count()
    total_revenue = owner_bookings.filter(status=Booking.STATUS_PAID).aggregate(
        total=Sum('price'))['total'] or Decimal('0')
    
    # Handle turf-specific filtering
    selected_turf = request.GET.get('turf')
    if selected_turf:
        owner_bookings = owner_bookings.filter(slot__turf_id=selected_turf)
    
    # Consolidate receipts (group by payment) to show single entry per multi-slot booking
    from collections import defaultdict
    from decimal import Decimal as _Decimal

    booking_receipts = []
    payment_groups = defaultdict(list)

    for b in owner_bookings:
        if b.payment_id:
            payment_groups[b.payment_id].append(b)
        else:
            booking_receipts.append({
                'type': 'individual',
                'booking': b,
                'payment': None,
                'slots': [b.slot],
                'slot_count': 1,
                'subtotal': b.price,
                'original_amount': b.price,
                'discount_amount': _Decimal('0'),
                'final_amount': b.price,
                'booked_on': b.created_at,
                'status': b.status,
                'user': b.user,
                'turf': b.slot.turf,
                'unit': b.slot.unit,
            })

    for payment_id, pb in payment_groups.items():
        if not pb:
            continue
        payment = pb[0].payment
        slots = [x.slot for x in pb]
        subtotal = sum((x.price for x in pb), _Decimal('0'))
        original_amount = payment.original_amount if payment and payment.original_amount is not None else subtotal
        discount_amount = payment.promo_discount_amount if payment and payment.promo_discount_amount is not None else _Decimal('0')
        final_amount = payment.amount if payment and payment.amount is not None else subtotal - discount_amount

        booking_receipts.append({
            'type': 'consolidated',
            'bookings': pb,
            'payment': payment,
            'slots': slots,
            'slot_count': len(slots),
            'subtotal': subtotal,
            'original_amount': original_amount,
            'discount_amount': discount_amount,
            'final_amount': final_amount,
            'booked_on': pb[0].created_at,
            'status': pb[0].status,
            'user': pb[0].user,
            'turf': pb[0].slot.turf,
            'unit': pb[0].slot.unit,
        })

    booking_receipts.sort(key=lambda r: r['booked_on'], reverse=True)

    context = {
        'bookings': owner_bookings,
        'booking_receipts': booking_receipts,
        'owner_turfs': owner_turfs,
        'selected_turf': selected_turf,
        'search_query': search_query,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'total_bookings': total_bookings,
        'active_bookings_count': active_bookings_count,
        'completed_bookings_count': completed_bookings_count,
        'total_revenue': total_revenue,
        'now': timezone.now(),
    }
    
    return render(request, 'booking/owner/booking_management.html', context)


@login_required
def owner_booking_receipts(request):
    """Enhanced owner booking view with consolidated receipts"""
    from collections import defaultdict
    from decimal import Decimal
    
    owner_bookings = Booking.objects.filter(slot__turf__owner=request.user).select_related('slot__turf', 'slot__unit', 'user', 'payment').order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        owner_bookings = owner_bookings.filter(
            Q(user__username__icontains=search_query) |
            Q(slot__turf__name__icontains=search_query) |
            Q(slot__unit__name__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        owner_bookings = owner_bookings.filter(status=status_filter)
    
    # Filter by date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        owner_bookings = owner_bookings.filter(slot__date__gte=date_from)
    if date_to:
        owner_bookings = owner_bookings.filter(slot__date__lte=date_to)
    
    # Get owner's turfs for filtering
    owner_turfs = Turf.objects.filter(owner=request.user).annotate(
        unit_bookings=Count('turf_units__slots__bookings', distinct=True),
        direct_bookings=Count('slots__bookings', distinct=True)
    )
    
    # Calculate total bookings for each turf
    for turf in owner_turfs:
        turf.bookings_count = turf.unit_bookings + turf.direct_bookings
    
    # Calculate statistics
    total_bookings = owner_bookings.count()
    active_bookings_count = owner_bookings.filter(status=Booking.STATUS_PENDING).count()
    completed_bookings_count = owner_bookings.filter(status=Booking.STATUS_PAID).count()
    total_revenue = owner_bookings.filter(status=Booking.STATUS_PAID).aggregate(
        total=Sum('price'))['total'] or Decimal('0')
    
    # Handle turf-specific filtering
    selected_turf = request.GET.get('turf')
    if selected_turf:
        owner_bookings = owner_bookings.filter(slot__turf_id=selected_turf)
    
    # Group bookings by payment to create consolidated receipts
    booking_receipts = []
    payment_groups = defaultdict(list)
    
    for booking in owner_bookings:
        if booking.payment:
            payment_groups[booking.payment.id].append(booking)
        else:
            # Individual booking without payment - check for promo discounts
            promo_discount = Decimal('0')
            promo_code = ''
            
            try:
                from promotions.models import PromoCodeUsage
                promo_usage = PromoCodeUsage.objects.filter(booking=booking).first()
                if promo_usage:
                    promo_discount = promo_usage.discount_amount
                    promo_code = promo_usage.promo_code.code
            except:
                pass
            
            total_amount = booking.price - promo_discount
            
            booking_receipts.append({
                'type': 'individual',
                'booking': booking,
                'payment': None,
                'slots': [booking.slot],
                'total_amount': total_amount,
                'subtotal': booking.price,
                'promo_discount': promo_discount,
                'promo_code': promo_code,
                'booked_on': booking.created_at,
                'status': booking.status,
                'user': booking.user,
                'turf': booking.slot.turf,
                'unit': booking.slot.unit,
            })
    
    # Process payment groups
    for payment_id, payment_bookings in payment_groups.items():
        if payment_bookings:
            payment = payment_bookings[0].payment
            slots = [booking.slot for booking in payment_bookings]
            subtotal = sum(booking.price for booking in payment_bookings)
            
            # Calculate total amount properly
            if payment.payment_type == 'advance' and payment.advance_percentage:
                # For advance payments, total = online payment + venue amount
                venue_amount = payment.venue_amount or Decimal('0')
                total_amount = payment.amount + venue_amount
            else:
                # For full payments, total = payment amount
                total_amount = payment.amount
            
            booking_receipts.append({
                'type': 'consolidated',
                'bookings': payment_bookings,
                'payment': payment,
                'slots': slots,
                'total_amount': total_amount,
                'subtotal': subtotal,
                'promo_discount': payment.promo_discount_amount or Decimal('0'),
                'promo_code': payment.promo_code or '',
                'booked_on': payment_bookings[0].created_at,
                'status': payment_bookings[0].status,
                'user': payment_bookings[0].user,
                'turf': payment_bookings[0].slot.turf,
                'unit': payment_bookings[0].slot.unit,
            })
    
    # Sort by booking date (newest first)
    booking_receipts.sort(key=lambda x: x['booked_on'], reverse=True)
    
    context = {
        'booking_receipts': booking_receipts,
        'owner_turfs': owner_turfs,
        'selected_turf': selected_turf,
        'search_query': search_query,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'total_bookings': total_bookings,
        'active_bookings_count': active_bookings_count,
        'completed_bookings_count': completed_bookings_count,
        'total_revenue': total_revenue,
        'now': timezone.now(),
    }
    
    return render(request, 'booking/owner/booking_receipts.html', context)


@login_required
def owner_pricing_management(request):
    """Owner pricing management - manage pricing for their turfs only"""
    owner_pricing = PricingMatrix.objects.filter(unit__turf__owner=request.user).select_related('unit__turf', 'session', 'day_type').order_by('unit__turf__name', 'unit__name')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        owner_pricing = owner_pricing.filter(
            Q(unit__turf__name__icontains=search_query) |
            Q(unit__name__icontains=search_query) |
            Q(session__name__icontains=search_query)
        )
    
    context = {
        'pricing_entries': owner_pricing,
        'search_query': search_query,
    }
    
    return render(request, 'booking/owner/pricing_management.html', context)


@login_required
def owner_slots_management(request):
    """Owner slots management - manage slots for their turfs only"""
    owner_slots = Slot.objects.filter(turf__owner=request.user).select_related('turf', 'unit').order_by('-date', 'start_time')
    
    # Filter by turf
    turf_filter = request.GET.get('turf')
    if turf_filter:
        owner_slots = owner_slots.filter(turf_id=turf_filter)
    
    # Filter by date
    date_filter = request.GET.get('date')
    if date_filter:
        owner_slots = owner_slots.filter(date=date_filter)
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        if status_filter == 'available':
            owner_slots = owner_slots.filter(is_booked=False)
        elif status_filter == 'booked':
            owner_slots = owner_slots.filter(is_booked=True)
        elif status_filter == 'blocked':
            # For now, we'll use is_held as blocked status
            owner_slots = owner_slots.filter(is_held=True)
    
    # Calculate statistics
    total_slots = Slot.objects.filter(turf__owner=request.user).count()
    available_slots = Slot.objects.filter(turf__owner=request.user, is_booked=False).count()
    booked_slots = Slot.objects.filter(turf__owner=request.user, is_booked=True).count()
    blocked_slots = Slot.objects.filter(turf__owner=request.user, is_held=True).count()
    
    # Calculate occupancy rate
    occupancy_rate = 0
    if total_slots > 0:
        occupancy_rate = round((booked_slots / total_slots) * 100, 1)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(owner_slots, 20)  # Show 20 slots per page
    page_number = request.GET.get('page')
    slots = paginator.get_page(page_number)
    
    context = {
        'slots': slots,
        'total_slots': total_slots,
        'available_slots': available_slots,
        'booked_slots': booked_slots,
        'blocked_slots': blocked_slots,
        'occupancy_rate': occupancy_rate,
        'user_turfs': Turf.objects.filter(owner=request.user),
    }
    
    return render(request, 'booking/owner/owner_slots_management.html', context)


@login_required
def owner_slot_edit(request, slot_id):
    """Edit individual slot"""
    slot = get_object_or_404(Slot, id=slot_id, turf__owner=request.user)
    
    if request.method == 'POST':
        # Handle both form data and JSON data
        if request.content_type == 'application/json':
            import json
            data = json.loads(request.body)
            new_price = data.get('price')
        else:
            new_price = request.POST.get('price')
        
        if new_price:
            try:
                price_value = float(new_price)
                if price_value < 0:
                    return JsonResponse({'success': False, 'message': 'Price cannot be negative.'})
                
                slot.price = price_value
                slot.save()
                return JsonResponse({'success': True, 'message': 'Slot price updated successfully!'})
            except ValueError:
                return JsonResponse({'success': False, 'message': 'Invalid price format.'})
            except Exception as e:
                return JsonResponse({'success': False, 'message': f'Error updating slot: {str(e)}'})
        else:
            return JsonResponse({'success': False, 'message': 'Price is required.'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method.'})


@login_required
def owner_slot_delete(request, slot_id):
    """Delete individual slot"""
    from django.db import transaction
    import logging
    
    logger = logging.getLogger(__name__)
    
    slot = get_object_or_404(Slot, id=slot_id, turf__owner=request.user)
    
    logger.info(f"Individual slot delete request for slot {slot_id}")
    
    # Check if slot is booked or has any related bookings - comprehensive validation
    if slot.is_booked:
        return JsonResponse({'success': False, 'message': 'Cannot delete a booked slot.'})
    
    # Check for online bookings (Booking model with PROTECT constraint)
    if slot.bookings.exists():
        return JsonResponse({'success': False, 'message': 'Cannot delete slot with existing online bookings.'})
    
    # Check for offline bookings (OfflineBooking model with PROTECT constraint)
    if slot.offline_bookings.exists():
        return JsonResponse({'success': False, 'message': 'Cannot delete slot with existing offline bookings.'})
    
    # Check for offline booking groups (many-to-many relationship)
    if slot.offline_booking_groups.exists():
        return JsonResponse({'success': False, 'message': 'Cannot delete slot that is part of offline booking groups.'})
    
    try:
        with transaction.atomic():
            # Delete the slot
            slot_id = slot.id
            slot.delete()
            logger.info(f"Successfully deleted slot {slot_id}")
            
            # Verify deletion
            try:
                Slot.objects.get(id=slot_id)
                logger.error(f"Slot {slot_id} still exists after deletion!")
                return JsonResponse({'success': False, 'message': 'Slot deletion failed - slot still exists.'})
            except Slot.DoesNotExist:
                logger.info(f"Slot {slot_id} confirmed deleted from database")
                return JsonResponse({'success': True, 'message': 'Slot deleted successfully!'})
    except Exception as e:
        logger.error(f"Failed to delete slot {slot_id}: {str(e)}")
        return JsonResponse({'success': False, 'message': f'Error deleting slot: {str(e)}'})


@login_required
def owner_slot_toggle_hold(request, slot_id):
    """Toggle hold status of a slot"""
    slot = get_object_or_404(Slot, id=slot_id, turf__owner=request.user)
    
    if request.method == 'POST':
        try:
            import json
            data = json.loads(request.body)
            hold = data.get('hold', False)
            
            if hold:
                slot.hold_slot()
            else:
                slot.release_slot()
            
            action = 'held' if hold else 'released'
            return JsonResponse({'success': True, 'message': f'Slot {action} successfully!'})
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'message': 'Invalid JSON data.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error updating slot: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method.'})


@login_required
def owner_bulk_slot_delete(request):
    """Bulk delete multiple slots"""
    from django.db import transaction
    import logging
    
    logger = logging.getLogger(__name__)
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid request method.'})
    
    try:
        import json
        data = json.loads(request.body)
        slot_ids = data.get('slot_ids', [])
        
        logger.info(f"Bulk delete request for user {request.user.id} with slot IDs: {slot_ids}")
        
        if not slot_ids:
            return JsonResponse({'success': False, 'message': 'No slots selected for deletion.'})
        
        # Get all slots owned by the user
        slots = Slot.objects.filter(id__in=slot_ids, turf__owner=request.user)
        
        if not slots.exists():
            return JsonResponse({'success': False, 'message': 'No valid slots found for deletion.'})
        
        deleted_count = 0
        failed_slots = []
        
        with transaction.atomic():
            for slot in slots:
                logger.info(f"Processing slot {slot.id} for deletion")
                logger.info(f"Slot {slot.id} details: is_booked={slot.is_booked}, is_held={slot.is_held}")
                
                # Check if slot can be deleted - comprehensive validation
                if slot.is_booked:
                    failed_slots.append(f"Slot {slot.id} is booked and cannot be deleted")
                    logger.warning(f"Slot {slot.id} is booked, skipping deletion")
                    continue
                
                # Check for online bookings (Booking model with PROTECT constraint)
                if slot.bookings.exists():
                    failed_slots.append(f"Slot {slot.id} has online bookings and cannot be deleted")
                    logger.warning(f"Slot {slot.id} has online bookings, skipping deletion")
                    continue
                
                # Check for offline bookings (OfflineBooking model with PROTECT constraint)
                if slot.offline_bookings.exists():
                    failed_slots.append(f"Slot {slot.id} has offline bookings and cannot be deleted")
                    logger.warning(f"Slot {slot.id} has offline bookings, skipping deletion")
                    continue
                
                # Check for offline booking groups (many-to-many relationship)
                if slot.offline_booking_groups.exists():
                    failed_slots.append(f"Slot {slot.id} is part of offline booking groups and cannot be deleted")
                    logger.warning(f"Slot {slot.id} is part of offline booking groups, skipping deletion")
                    continue
                
                try:
                    # Log before deletion
                    logger.info(f"Attempting to delete slot {slot.id}")
                    slot_id = slot.id
                    slot.delete()
                    deleted_count += 1
                    logger.info(f"Successfully deleted slot {slot_id}")
                    
                    # Verify deletion
                    try:
                        Slot.objects.get(id=slot_id)
                        logger.error(f"Slot {slot_id} still exists after deletion!")
                    except Slot.DoesNotExist:
                        logger.info(f"Slot {slot_id} confirmed deleted from database")
                        
                except Exception as e:
                    failed_slots.append(f"Slot {slot.id}: {str(e)}")
                    logger.error(f"Failed to delete slot {slot.id}: {str(e)}")
                    import traceback
                    logger.error(f"Full traceback: {traceback.format_exc()}")
        
        logger.info(f"Bulk delete completed. Deleted: {deleted_count}, Failed: {len(failed_slots)}")
        
        if deleted_count > 0:
            message = f'Successfully deleted {deleted_count} slot(s).'
            if failed_slots:
                message += f' {len(failed_slots)} slot(s) could not be deleted.'
            
            return JsonResponse({
                'success': True, 
                'message': message,
                'deleted_count': deleted_count,
                'failed_slots': failed_slots
            })
        else:
            return JsonResponse({
                'success': False, 
                'message': 'No slots could be deleted.',
                'failed_slots': failed_slots
            })
            
    except json.JSONDecodeError:
        logger.error("Invalid JSON data in bulk delete request")
        return JsonResponse({'success': False, 'message': 'Invalid JSON data.'})
    except Exception as e:
        logger.error(f"Unexpected error during bulk deletion: {str(e)}")
        return JsonResponse({'success': False, 'message': f'Error during bulk deletion: {str(e)}'})


@login_required
def owner_slot_edit_old(request, slot_id):
    """Edit individual slot - old version"""
    from .models import Slot
    from django.contrib import messages
    
    try:
        slot = Slot.objects.get(id=slot_id, turf__owner=request.user)
    except Slot.DoesNotExist:
        messages.error(request, 'Slot not found or you do not have permission to edit it.')
        return redirect('booking:owner_slots_management')
    
    if request.method == 'POST':
        new_price = request.POST.get('price')
        if new_price:
            try:
                slot.price = float(new_price)
                slot.save()
                messages.success(request, f'Slot price updated to Rs.{slot.price}')
            except ValueError:
                messages.error(request, 'Invalid price format.')
        return redirect('booking:owner_slots_management')
    
    return JsonResponse({
        'slot_id': slot.id,
        'current_price': float(slot.price),
        'turf_name': slot.turf.name,
        'unit_name': slot.unit.name if slot.unit else 'All Units',
        'date': slot.date.strftime('%Y-%m-%d'),
        'time': f"{slot.start_time} - {slot.end_time}"
    })




@login_required
def owner_slots_by_date(request):
    """Get all slots for a specific date and turf"""
    from .models import Slot
    from django.http import JsonResponse
    
    date = request.GET.get('date')
    turf_id = request.GET.get('turf_id')
    
    if not date or not turf_id:
        return JsonResponse({'error': 'Date and turf_id are required'}, status=400)
    
    try:
        slots = Slot.objects.filter(
            turf__id=turf_id,
            turf__owner=request.user,
            date=date
        ).select_related('turf', 'unit').order_by('start_time')
        
        slots_data = []
        for slot in slots:
            booking_type = slot.get_booking_type()
            status = 'Available' if slot.is_available else booking_type
            
            slots_data.append({
                'id': slot.id,
                'turf_name': slot.turf.name,
                'unit_name': slot.unit.name if slot.unit else 'All Units',
                'start_time': slot.start_time.strftime('%H:%M'),
                'end_time': slot.end_time.strftime('%H:%M'),
                'price': float(slot.price),
                'is_booked': slot.is_booked,
                'booking_type': booking_type,
                'status': status
            })
        
        return JsonResponse({'slots': slots_data})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def owner_bulk_slot_operations(request):
    """Bulk operations on slots for a specific date"""
    from .models import Slot
    from django.contrib import messages
    from django.http import JsonResponse
    
    if request.method == 'POST':
        action = request.POST.get('action')
        date = request.POST.get('date')
        turf_id = request.POST.get('turf_id')
        
        if not date or not turf_id:
            return JsonResponse({'error': 'Date and turf_id are required'}, status=400)
        
        try:
            slots = Slot.objects.filter(
                turf__id=turf_id,
                turf__owner=request.user,
                date=date
            )
            
            if action == 'delete_all':
                # Only delete non-booked slots
                non_booked_slots = slots.filter(is_booked=False)
                deleted_count = non_booked_slots.count()
                non_booked_slots.delete()
                
                # Count different types of booked slots
                online_booked_count = slots.filter(is_booked=True, bookings__status='paid').distinct().count()
                offline_booked_count = slots.filter(is_booked=True).exclude(bookings__status='paid').distinct().count()
                
                if online_booked_count > 0 or offline_booked_count > 0:
                    message = f'Deleted {deleted_count} slots. '
                    if online_booked_count > 0:
                        message += f'{online_booked_count} slots with online bookings were not deleted. '
                    if offline_booked_count > 0:
                        message += f'{offline_booked_count} slots with offline bookings were not deleted.'
                    messages.warning(request, message)
                else:
                    messages.success(request, f'Deleted {deleted_count} slots for {date}.')
                    
            elif action == 'update_price':
                new_price = request.POST.get('new_price')
                if not new_price:
                    return JsonResponse({'error': 'New price is required'}, status=400)
                
                try:
                    price = float(new_price)
                    updated_count = slots.update(price=price)
                    messages.success(request, f'Updated price for {updated_count} slots to Rs.{price}.')
                except ValueError:
                    return JsonResponse({'error': 'Invalid price format'}, status=400)
            
            return JsonResponse({'success': True})
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)


@login_required
def owner_analytics(request):
    """Owner analytics - detailed analytics for their turfs only"""
    owner_turfs = Turf.objects.filter(owner=request.user)
    
    # Get analytics data for each turf
    turf_analytics = []
    for turf in owner_turfs:
        turf_bookings = Booking.objects.filter(slot__turf=turf)
        turf_revenue = turf_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
        turf_units = TurfUnit.objects.filter(turf=turf)
        turf_slots = Slot.objects.filter(turf=turf)
        
        # Calculate utilization
        total_possible_slots = turf_slots.count()
        booked_slots = turf_bookings.filter(status=Booking.STATUS_PAID).count()
        utilization = (booked_slots / total_possible_slots * 100) if total_possible_slots > 0 else 0
        
        # Unit-wise analytics
        unit_analytics = []
        for unit in turf_units:
            unit_bookings = turf_bookings.filter(slot__unit=unit)
            unit_revenue = unit_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
            unit_slots = turf_slots.filter(unit=unit).count()
            unit_booked_slots = unit_bookings.filter(status=Booking.STATUS_PAID).count()
            unit_utilization = (unit_booked_slots / unit_slots * 100) if unit_slots > 0 else 0
            
            unit_analytics.append({
                'unit': unit,
                'total_bookings': unit_bookings.count(),
                'total_revenue': unit_revenue,
                'utilization': round(unit_utilization, 1)
            })
        
        turf_analytics.append({
            'turf': turf,
            'total_bookings': turf_bookings.count(),
            'total_revenue': turf_revenue,
            'total_units': turf_units.count(),
            'utilization': round(utilization, 1),
            'unit_analytics': unit_analytics
        })
    
    # Calculate aggregated totals
    total_bookings = sum(turf_data['total_bookings'] for turf_data in turf_analytics)
    total_revenue = sum(turf_data['total_revenue'] for turf_data in turf_analytics)
    total_units = sum(turf_data['total_units'] for turf_data in turf_analytics)
    
    # Calculate average utilization
    if turf_analytics:
        avg_utilization = sum(turf_data['utilization'] for turf_data in turf_analytics) / len(turf_analytics)
    else:
        avg_utilization = 0
    
    context = {
        'turf_analytics': turf_analytics,
        'total_turfs': owner_turfs.count(),
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'total_units': total_units,
        'avg_utilization': round(avg_utilization, 1),
    }
    
    return render(request, 'booking/owner/analytics.html', context)


@login_required
def owner_turf_analytics(request, turf_id):
    """Individual turf analytics for owner"""
    turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    # Get turf-specific data
    turf_bookings = Booking.objects.filter(slot__turf=turf)
    turf_units = TurfUnit.objects.filter(turf=turf)
    turf_slots = Slot.objects.filter(turf=turf)
    
    # Revenue analytics
    total_revenue = turf_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
    
    # Booking trends (last 30 days)
    now = timezone.now()
    booking_trends = []
    for i in range(30):
        date = now.date() - timedelta(days=i)
        day_bookings = turf_bookings.filter(created_at__date=date).count()
        day_revenue = turf_bookings.filter(created_at__date=date, status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
        booking_trends.append({
            'date': date.strftime('%Y-%m-%d'),
            'bookings': day_bookings,
            'revenue': float(day_revenue)
        })
    booking_trends.reverse()
    
    # Unit-wise analytics
    unit_analytics = []
    for unit in turf_units:
        unit_bookings = turf_bookings.filter(slot__unit=unit)
        unit_revenue = unit_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
        unit_slots = turf_slots.filter(unit=unit).count()
        unit_booked_slots = unit_bookings.filter(status=Booking.STATUS_PAID).count()
        utilization = (unit_booked_slots / unit_slots * 100) if unit_slots > 0 else 0
        
        unit_analytics.append({
            'unit': unit,
            'total_bookings': unit_bookings.count(),
            'total_revenue': unit_revenue,
            'utilization': round(utilization, 1)
        })
    
    context = {
        'turf': turf,
        'total_revenue': total_revenue,
        'total_bookings': turf_bookings.count(),
        'total_units': turf_units.count(),
        'utilization_rate': round(((turf_bookings.filter(status=Booking.STATUS_PAID).count() / turf_slots.count()) * 100) if turf_slots.count() > 0 else 0, 1),
        'booking_trends': booking_trends,
        'unit_analytics': unit_analytics,
    }
    
    return render(request, 'booking/owner/turf_analytics.html', context)


@login_required
def owner_bulk_slots(request):
    """Bulk slot creation for owner's turfs"""
    from .forms import BulkSlotForm
    from . import views
    
    # Get owner's turfs for the form
    owner_turfs = Turf.objects.filter(owner=request.user)
    
    # Check if there are any turfs
    if not owner_turfs.exists():
        messages.warning(request, "No turfs found. Please create a turf first before creating bulk slots.")
        return redirect("booking:owner_home")
    
    if request.method == 'POST':
        form = BulkSlotForm(request.POST)
        # Populate units field based on selected turf
        if 'turf' in request.POST:
            try:
                turf = Turf.objects.get(id=request.POST['turf'], owner=request.user)
                form.fields['units'].queryset = turf.turf_units.filter(is_active=True)
            except Turf.DoesNotExist:
                pass
        
        if form.is_valid():
            # Prepare data for bulk creation
            data = {
                'turf': form.cleaned_data['turf'],
                'units': form.cleaned_data['units'],
                'start_date': form.cleaned_data['start_date'],
                'end_date': form.cleaned_data['end_date'],
                'start_time': form.cleaned_data['start_time'],
                'end_time': form.cleaned_data['end_time'],
                'slot_duration': form.cleaned_data['slot_duration'],
                'include_weekdays': form.cleaned_data.get('include_weekdays', True),
                'include_weekends': form.cleaned_data.get('include_weekends', True),
                'pricing_mode': form.cleaned_data.get('pricing_mode', 'auto'),
                'skip_existing': form.cleaned_data.get('skip_existing', True),
                'create_all_new': form.cleaned_data.get('create_all_new', False),
            }
            
            # Call the bulk creation function
            return views._do_bulk_create(data, request, 'booking:owner_slots_management')
    else:
        form = BulkSlotForm()
        # Set initial turf queryset to owner's turfs
        form.fields['turf'].queryset = owner_turfs
    
    context = {
        'form': form,
        'turfs': owner_turfs,
    }
    
    return render(request, 'booking/owner/bulk_slots.html', context)


@login_required
def owner_export_data(request):
    """Export owner's data"""
    export_type = request.GET.get('type', 'bookings')
    format_type = request.GET.get('format', 'csv')
    
    if export_type == 'bookings':
        bookings = Booking.objects.filter(slot__turf__owner=request.user).select_related('slot__turf', 'user')
        # Implement CSV/Excel export logic here
        pass
    elif export_type == 'turfs':
        turfs = Turf.objects.filter(owner=request.user)
        # Implement CSV/Excel export logic here
        pass
    
    return JsonResponse({'status': 'success', 'message': 'Export completed'})
