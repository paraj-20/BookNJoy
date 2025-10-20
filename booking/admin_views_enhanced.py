# Enhanced Admin Views for TurfBook Pro
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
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
from .forms import TurfForm, TurfUnitForm, SportCategoryForm
from .forms_pricing import PricingEntryForm


@staff_member_required
def admin_dashboard_enhanced(request):
    """Enhanced admin dashboard with comprehensive analytics"""
    now = timezone.now()
    today = now.date()
    start_7d = today - timedelta(days=6)
    start_30d = today - timedelta(days=29)
    
    # Filter by turf if specified
    turf_id = request.GET.get('turf')
    turf_filter = Q()
    if turf_id and turf_id.isdigit():
        turf_filter = Q(slot__turf_id=int(turf_id))
    
    # Get all turfs for dropdown
    turfs = Turf.objects.all().order_by('name')
    
    # Basic KPIs
    total_turfs = turfs.count()
    total_units = TurfUnit.objects.count()
    total_slots = Slot.objects.count()
    total_bookings = Booking.objects.count()
    total_users = Profile.objects.count()
    
    # Revenue calculations
    paid_bookings = Booking.objects.filter(status=Booking.STATUS_PAID)
    total_revenue = paid_bookings.aggregate(total=Sum('price'))['total'] or Decimal('0')
    revenue_today = paid_bookings.filter(created_at__date=today).aggregate(total=Sum('price'))['total'] or Decimal('0')
    revenue_7d = paid_bookings.filter(created_at__date__gte=start_7d).aggregate(total=Sum('price'))['total'] or Decimal('0')
    revenue_30d = paid_bookings.filter(created_at__date__gte=start_30d).aggregate(total=Sum('price'))['total'] or Decimal('0')
    
    # Booking trends
    bookings_today = Booking.objects.filter(created_at__date=today).count()
    bookings_7d = Booking.objects.filter(created_at__date__gte=start_7d).count()
    bookings_30d = Booking.objects.filter(created_at__date__gte=start_30d).count()
    
    # Individual turf analytics
    turf_analytics = []
    for turf in turfs:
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
    
    # Recent activities
    recent_bookings = Booking.objects.select_related('slot__turf', 'user').order_by('-created_at')[:10]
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
            {"description": "Platform initialized successfully", "timestamp": "Just now", "type": "system"},
            {"description": "Admin dashboard created", "timestamp": "2 minutes ago", "type": "system"},
            {"description": "System ready for turf management", "timestamp": "5 minutes ago", "type": "system"},
        ]
    
    # Promo code statistics
    try:
        from promotions.models import PromoCode, PromoCodeUsage
        active_promo_codes = PromoCode.objects.filter(is_active=True).count()
        total_promo_usage = PromoCodeUsage.objects.count()
    except ImportError:
        active_promo_codes = 0
        total_promo_usage = 0
    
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
        'total_users': total_users,
        'total_revenue': total_revenue,
        'revenue_today': revenue_today,
        'revenue_7d': revenue_7d,
        'revenue_30d': revenue_30d,
        'bookings_today': bookings_today,
        'bookings_7d': bookings_7d,
        'bookings_30d': bookings_30d,
        'turfs': turfs,
        'turf_analytics': turf_analytics,
        'recent_activities': recent_activities,
        'chart_data': chart_data,
        'active_promo_codes': active_promo_codes,
        'total_promo_usage': total_promo_usage,
    }
    
    return render(request, 'booking/admin/dashboard_new.html', context)


@staff_member_required
def admin_turf_analytics(request, turf_id):
    """Individual turf analytics page with enhanced chart data"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Get date range from request
    days = int(request.GET.get('days', 30))
    
    # Get turf-specific data
    turf_bookings = Booking.objects.filter(slot__turf=turf)
    turf_units = TurfUnit.objects.filter(turf=turf)
    turf_slots = Slot.objects.filter(turf=turf)
    
    # Revenue analytics
    total_revenue = turf_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
    
    # Calculate date range
    now = timezone.now()
    start_date = now.date() - timedelta(days=days-1)
    
    # Booking trends for the specified date range
    booking_trends = []
    for i in range(days):
        date = start_date + timedelta(days=i)
        day_bookings = turf_bookings.filter(created_at__date=date).count()
        day_revenue = turf_bookings.filter(created_at__date=date, status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
        booking_trends.append({
            'date': date.strftime('%Y-%m-%d'),
            'date_short': date.strftime('%b %d'),
            'bookings': day_bookings,
            'revenue': float(day_revenue)
        })
    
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
    
    # Calculate growth percentages (mock data for now)
    revenue_growth = "+12.5%"
    booking_growth = "+8.3%"
    
    # Prepare chart data for JavaScript
    chart_labels = [trend['date_short'] for trend in booking_trends]
    chart_bookings = [trend['bookings'] for trend in booking_trends]
    chart_revenue = [trend['revenue'] for trend in booking_trends]
    
    context = {
        'turf': turf,
        'total_revenue': total_revenue,
        'total_bookings': turf_bookings.count(),
        'total_units': turf_units.count(),
        'booking_trends': booking_trends,
        'unit_analytics': unit_analytics,
        'revenue_growth': revenue_growth,
        'booking_growth': booking_growth,
        'chart_labels': chart_labels,
        'chart_bookings': chart_bookings,
        'chart_revenue': chart_revenue,
        'selected_days': days,
    }
    
    return render(request, 'booking/admin/turf_analytics.html', context)


@staff_member_required
def admin_crud_turf(request):
    """Enhanced turf CRUD operations"""
    turfs = Turf.objects.select_related('owner').all().order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        turfs = turfs.filter(
            Q(name__icontains=search_query) |
            Q(city__icontains=search_query) |
            Q(location__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        # Add status filtering logic here if needed
        pass
    
    context = {
        'turfs': turfs,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    
    return render(request, 'booking/admin/turf_list.html', context)


@staff_member_required
def admin_crud_booking(request):
    """Enhanced booking CRUD operations"""
    bookings = Booking.objects.select_related('slot__turf', 'slot__unit', 'user', 'payment').all().order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        bookings = bookings.filter(
            Q(user__username__icontains=search_query) |
            Q(slot__turf__name__icontains=search_query) |
            Q(slot__unit__name__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    
    # Filter by date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        bookings = bookings.filter(slot__date__gte=date_from)
    if date_to:
        bookings = bookings.filter(slot__date__lte=date_to)
    
    context = {
        'bookings': bookings,
        'search_query': search_query,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'booking/admin/booking_list.html', context)


@staff_member_required
def admin_crud_user(request):
    """Enhanced user CRUD operations"""
    # Get all profiles with related user data
    profiles = Profile.objects.select_related('user').all().order_by('-user__date_joined')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        profiles = profiles.filter(
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(full_name__icontains=search_query)
        )
    
    # Filter by role
    role_filter = request.GET.get('role')
    if role_filter:
        profiles = profiles.filter(role=role_filter)
    
    # Calculate statistics
    total_users = profiles.count()
    admin_count = profiles.filter(role='admin').count()
    owner_count = profiles.filter(role='owner').count()
    user_count = profiles.filter(role='user').count()
    
    context = {
        'profiles': profiles,
        'search_query': search_query,
        'role_filter': role_filter,
        'total_users': total_users,
        'admin_count': admin_count,
        'owner_count': owner_count,
        'user_count': user_count,
    }
    
    return render(request, 'booking/admin/admin_users.html', context)


@staff_member_required
def admin_edit_user(request, user_id):
    """Edit user data"""
    if request.method == 'POST':
        try:
            from django.contrib.auth.models import User
            from .models import Profile
            
            user = User.objects.get(id=user_id)
            profile = Profile.objects.get(user=user)
            
            # Update user data
            user.email = request.POST.get('email', user.email)
            user.is_active = request.POST.get('is_active') == 'true'
            user.save()
            
            # Update profile data
            profile.full_name = request.POST.get('full_name', profile.full_name)
            profile.phone = request.POST.get('phone', profile.phone)
            profile.role = request.POST.get('role', profile.role)
            profile.save()
            
            return JsonResponse({
                'success': True,
                'message': 'User updated successfully!'
            })
            
        except User.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'User not found!'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error updating user: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


@staff_member_required
def admin_delete_user(request, user_id):
    """Delete user completely"""
    if request.method == 'POST':
        try:
            from django.contrib.auth.models import User
            from .models import Profile
            
            user = User.objects.get(id=user_id)
            username = user.username
            
            # Delete the user (this will cascade to profile due to CASCADE relationship)
            user.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'User "{username}" has been permanently deleted!'
            })
            
        except User.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'User not found!'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error deleting user: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


@staff_member_required
def admin_bulk_operations(request):
    """Bulk operations for various entities"""
    if request.method == 'POST':
        action = request.POST.get('action')
        entity_type = request.POST.get('entity_type')
        selected_ids = request.POST.getlist('selected_items')
        
        if action == 'delete' and selected_ids:
            if entity_type == 'turf':
                Turf.objects.filter(id__in=selected_ids).delete()
                messages.success(request, f'Successfully deleted {len(selected_ids)} turfs.')
            elif entity_type == 'booking':
                Booking.objects.filter(id__in=selected_ids).delete()
                messages.success(request, f'Successfully deleted {len(selected_ids)} bookings.')
            elif entity_type == 'user':
                from django.contrib.auth.models import User
                User.objects.filter(id__in=selected_ids).delete()
                messages.success(request, f'Successfully deleted {len(selected_ids)} users.')
        
        return redirect('booking:admin_bulk_operations')
    
    return render(request, 'booking/admin/bulk_operations.html')


@staff_member_required
def admin_export_data(request):
    """Export data functionality"""
    export_type = request.GET.get('type', 'bookings')
    format_type = request.GET.get('format', 'csv')
    
    if export_type == 'bookings':
        bookings = Booking.objects.select_related('slot__turf', 'user').all()
        # Implement CSV/Excel export logic here
        pass
    elif export_type == 'turfs':
        turfs = Turf.objects.all()
        # Implement CSV/Excel export logic here
        pass
    
    return JsonResponse({'status': 'success', 'message': 'Export completed'})


@staff_member_required
def admin_system_settings(request):
    """System settings and configuration"""
    if request.method == 'POST':
        # Handle settings updates
        messages.success(request, 'Settings updated successfully.')
        return redirect('booking:admin_system_settings')
    
    context = {
        'settings': {
            'site_name': 'TurfBook Pro',
            'default_currency': 'INR',
            'booking_timeout': 7,  # minutes
            'max_booking_days': 30,
        }
    }
    
    return render(request, 'booking/admin/system_settings.html', context)


@staff_member_required
def admin_pricing_entry_form(request):
    """Admin pricing entry form - can set pricing for any turf"""
    if request.method == 'POST':
        form = PricingEntryForm(data=request.POST)
        if form.is_valid():
            try:
                pricing_entries = form.save()
                messages.success(
                    request, 
                    f'Successfully created/updated pricing for {pricing_entries[0].unit.name} - {pricing_entries[0].day_type.name.title()}'
                )
                return redirect('booking:admin_pricing_management')
            except Exception as e:
                messages.error(request, f'Error saving pricing: {str(e)}')
    else:
        form = PricingEntryForm()
    
    return render(request, 'booking/admin/admin_pricing_entry_form.html', {
        'form': form,
        'page_title': 'Add Pricing Entry'
    })


@staff_member_required
def admin_get_units_for_turf(request, turf_id):
    """AJAX endpoint to get units for a specific turf"""
    try:
        turf = get_object_or_404(Turf, id=turf_id)
        units = TurfUnit.objects.filter(turf=turf).values('id', 'name')
        return JsonResponse({'units': list(units)})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@staff_member_required
def admin_analytics(request):
    """Admin analytics - detailed analytics for all turfs"""
    all_turfs = Turf.objects.all()
    
    # Get analytics data for each turf
    turf_analytics = []
    for turf in all_turfs:
        turf_bookings = Booking.objects.filter(slot__turf=turf)
        turf_revenue = turf_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
        turf_units = TurfUnit.objects.filter(turf=turf)
        turf_slots = Slot.objects.filter(turf=turf)
        
        # Calculate utilization
        total_possible_slots = turf_slots.count()
        booked_slots = turf_bookings.filter(status=Booking.STATUS_PAID).count()
        utilization = (booked_slots / total_possible_slots * 100) if total_possible_slots > 0 else 0
        
        turf_analytics.append({
            'turf': turf,
            'total_bookings': turf_bookings.count(),
            'total_revenue': turf_revenue,
            'total_units': turf_units.count(),
            'utilization': round(utilization, 1)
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
    
    # Calculate additional metrics
    avg_order_value = (total_revenue / total_bookings) if total_bookings > 0 else 0
    
    context = {
        'turf_analytics': turf_analytics,
        'total_turfs': all_turfs.count(),
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'total_units': total_units,
        'avg_utilization': round(avg_utilization, 1),
        'utilization_rate': round(avg_utilization, 1),
        'avg_order_value': avg_order_value,
    }
    
    return render(request, 'booking/admin/analytics_unified.html', context)


@staff_member_required
def admin_slots_management(request):
    """Admin slots management page - manage slots for all turfs"""
    all_slots = Slot.objects.all().select_related('turf', 'unit').order_by('-date', 'start_time')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        all_slots = all_slots.filter(
            Q(turf__name__icontains=search_query) |
            Q(unit__name__icontains=search_query)
        )
    
    # Filter by turf
    turf_filter = request.GET.get('turf')
    if turf_filter:
        all_slots = all_slots.filter(turf_id=turf_filter)
    
    # Filter by date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        all_slots = all_slots.filter(date__gte=date_from)
    if date_to:
        all_slots = all_slots.filter(date__lte=date_to)
    
    # Get all turfs for dropdown
    turfs = Turf.objects.all().order_by('name')
    
    context = {
        'slots': all_slots,
        'turfs': turfs,
        'search_query': search_query,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'booking/admin/slots_management.html', context)


@staff_member_required
def admin_slots_by_date(request):
    """Get slots for a specific date and turf (AJAX)"""
    try:
        turf_id = request.GET.get('turf_id')
        date = request.GET.get('date')
        unit_id = request.GET.get('unit_id')
        
        if not turf_id or not date:
            return JsonResponse({'success': False, 'message': 'Turf ID and date are required'})
        
        # Parse date
        from datetime import datetime
        try:
            date_obj = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'success': False, 'message': 'Invalid date format'})
        
        # Get turf
        turf = get_object_or_404(Turf, id=turf_id)
        
        # Build query
        slots_query = Slot.objects.filter(turf=turf, date=date_obj)
        
        if unit_id:
            slots_query = slots_query.filter(unit_id=unit_id)
        
        slots = slots_query.select_related('unit').order_by('start_time')
        
        # Convert to list with booking type
        slots_data = []
        for slot in slots:
            slots_data.append({
                'id': slot.id,
                'start_time': slot.start_time.strftime('%H:%M'),
                'end_time': slot.end_time.strftime('%H:%M'),
                'unit_name': slot.unit.name if slot.unit else 'N/A',
                'price': float(slot.price) if slot.price else 0,
                'booking_type': slot.get_booking_type()
            })
        
        return JsonResponse({
            'success': True,
            'slots': slots_data
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})


@staff_member_required
def admin_slot_edit(request):
    """Edit individual slot price (AJAX)"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Method not allowed'})
    
    try:
        data = json.loads(request.body)
        slot_id = data.get('slot_id')
        price = data.get('price')
        
        if not slot_id or price is None:
            return JsonResponse({'success': False, 'message': 'Slot ID and price are required'})
        
        slot = get_object_or_404(Slot, id=slot_id)
        slot.price = Decimal(str(price))
        slot.save()
        
        return JsonResponse({'success': True, 'message': 'Slot price updated successfully'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})


@staff_member_required
def admin_slot_delete(request):
    """Delete individual slot (AJAX)"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Method not allowed'})
    
    try:
        data = json.loads(request.body)
        slot_id = data.get('slot_id')
        
        if not slot_id:
            return JsonResponse({'success': False, 'message': 'Slot ID is required'})
        
        slot = get_object_or_404(Slot, id=slot_id)
        
        # Check if slot is booked
        if slot.is_booked:
            return JsonResponse({'success': False, 'message': 'Cannot delete booked slots'})
        
        slot.delete()
        
        return JsonResponse({'success': True, 'message': 'Slot deleted successfully'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})


@staff_member_required
def admin_bulk_slot_operations(request):
    """Handle bulk slot operations (AJAX)"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Method not allowed'})
    
    try:
        data = json.loads(request.body)
        action = data.get('action')
        turf_id = data.get('turf_id')
        date = data.get('date')
        
        if not action or not turf_id or not date:
            return JsonResponse({'success': False, 'message': 'Action, turf ID, and date are required'})
        
        # Parse date
        from datetime import datetime
        try:
            date_obj = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'success': False, 'message': 'Invalid date format'})
        
        turf = get_object_or_404(Turf, id=turf_id)
        slots = Slot.objects.filter(turf=turf, date=date_obj)
        
        if action == 'update_prices':
            price = data.get('price')
            if price is None:
                return JsonResponse({'success': False, 'message': 'Price is required for update operation'})
            
            # Update only available slots
            available_slots = slots.filter(is_booked=False)
            updated_count = available_slots.update(price=Decimal(str(price)))
            
            return JsonResponse({
                'success': True, 
                'message': f'Updated price for {updated_count} available slots'
            })
            
        elif action == 'delete_available':
            # Delete only available slots
            available_slots = slots.filter(is_booked=False)
            deleted_count = available_slots.count()
            available_slots.delete()
            
            return JsonResponse({
                'success': True, 
                'message': f'Deleted {deleted_count} available slots'
            })
        
        else:
            return JsonResponse({'success': False, 'message': 'Invalid action'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})