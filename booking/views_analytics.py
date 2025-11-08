# booking/views_analytics.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, Avg, Q, F
from django.core.paginator import Paginator
from datetime import datetime, timedelta, date
from decimal import Decimal
import json
import csv
from io import StringIO

from .models import Turf, TurfUnit, Booking, OfflineBooking, Slot
from .models_analytics import AnalyticsReport
from .analytics_service import AdvancedAnalyticsService
from booking.utils import is_owner, is_admin

@login_required
@user_passes_test(is_owner)
def advanced_analytics_dashboard(request):
    """Advanced analytics dashboard for owners"""
    # Get owner's turfs
    turfs = Turf.objects.filter(owner=request.user)
    
    if not turfs.exists():
        messages.warning(request, "You don't have any turfs yet. Please add a turf first.")
        return redirect('booking:owner_turf_form')
    
    # Get selected turf or default to first turf
    turf_id = request.GET.get('turf_id')
    if turf_id:
        selected_turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    else:
        selected_turf = turfs.first()
    
    # Get date range
    date_range = request.GET.get('date_range', '30')  # Default to last 30 days
    end_date = timezone.now().date()
    
    if date_range == '7':
        start_date = end_date - timedelta(days=7)
    elif date_range == '30':
        start_date = end_date - timedelta(days=30)
    elif date_range == '90':
        start_date = end_date - timedelta(days=90)
    elif date_range == '365':
        start_date = end_date - timedelta(days=365)
    else:
        start_date = end_date - timedelta(days=30)
    
    # Calculate summary metrics
    summary_metrics = calculate_summary_metrics(selected_turf, start_date, end_date)
    
    # Get recent bookings
    recent_bookings = Booking.objects.filter(
        slot__turf=selected_turf,
        created_at__gte=start_date
    ).select_related('user', 'slot', 'slot__unit').order_by('-created_at')[:10]
    
    # Get top customers
    top_customers = get_top_customers(selected_turf, start_date, end_date)
    
    # Get unit performance
    unit_performance = get_unit_performance(selected_turf, start_date, end_date)
    
    # Get daily data for charts
    daily_data = get_daily_data(selected_turf, start_date, end_date)
    
    # Get revenue breakdown by time periods
    revenue_breakdown = get_revenue_breakdown(selected_turf, start_date, end_date)
    
    # Get loyalty analysis for customer insights
    loyalty_analysis = get_loyalty_analysis(selected_turf, start_date, end_date)
    
    # Get customer trends for chart
    customer_trends = get_customer_trends(selected_turf, start_date, end_date)
    
    context = {
        'turfs': turfs,
        'selected_turf': selected_turf,
        'date_range': date_range,
        'start_date': start_date,
        'end_date': end_date,
        'summary_metrics': summary_metrics,
        'recent_bookings': recent_bookings,
        'top_customers': top_customers,
        'unit_performance': unit_performance,
        'daily_data': daily_data,
        'revenue_breakdown': revenue_breakdown,
        'loyalty_analysis': loyalty_analysis,
        'customer_trends': customer_trends,
    }
    
    return render(request, 'booking/owner/advanced_analytics_dashboard.html', context)

@login_required
@user_passes_test(is_owner)
def analytics_api(request):
    """API endpoint for analytics data"""
    turf_id = request.GET.get('turf_id')
    date_range = request.GET.get('date_range', '30')
    chart_type = request.GET.get('chart_type', 'revenue')
    
    if not turf_id:
        return JsonResponse({'error': 'Turf ID is required'}, status=400)
    
    turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    # Calculate date range
    end_date = timezone.now().date()
    if date_range == '7':
        start_date = end_date - timedelta(days=7)
    elif date_range == '30':
        start_date = end_date - timedelta(days=30)
    elif date_range == '90':
        start_date = end_date - timedelta(days=90)
    else:
        start_date = end_date - timedelta(days=30)
    
    analytics_service = AdvancedAnalyticsService(turf_id=turf_id)
    
    if chart_type == 'revenue':
        data = get_revenue_chart_data(turf, start_date, end_date)
    elif chart_type == 'bookings':
        data = get_bookings_chart_data(turf, start_date, end_date)
    elif chart_type == 'utilization':
        data = get_utilization_chart_data(turf, start_date, end_date)
    elif chart_type == 'units':
        data = get_units_chart_data(turf, start_date, end_date)
    elif chart_type == 'customers':
        data = get_customers_chart_data(turf, start_date, end_date)
    else:
        data = get_revenue_chart_data(turf, start_date, end_date)
    
    return JsonResponse(data)

@login_required
@user_passes_test(is_owner)
def unit_analytics_detail(request, unit_id):
    """Detailed unit analytics"""
    unit = get_object_or_404(TurfUnit, id=unit_id, turf__owner=request.user)
    
    # Get date range
    date_range = request.GET.get('date_range', '30')
    end_date = timezone.now().date()
    
    if date_range == '7':
        start_date = end_date - timedelta(days=7)
    elif date_range == '30':
        start_date = end_date - timedelta(days=30)
    elif date_range == '90':
        start_date = end_date - timedelta(days=90)
    else:
        start_date = end_date - timedelta(days=30)
    
    # Get unit analytics
    analytics_service = AdvancedAnalyticsService(turf_id=unit.turf.id)
    unit_analytics = analytics_service.calculate_unit_analytics()
    
    # Get bookings for this unit
    bookings = Booking.objects.filter(
        slot__unit=unit,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    ).select_related('user', 'slot').order_by('-created_at')
    
    # Get offline bookings
    offline_bookings = OfflineBooking.objects.filter(
        slot__unit=unit,
        slot__date__range=[start_date, end_date],
        status=OfflineBooking.STATUS_CONFIRMED
    ).select_related('slot').order_by('-created_at')
    
    # Calculate metrics
    total_bookings = bookings.count() + offline_bookings.count()
    total_revenue = sum(booking.price for booking in bookings) + sum(booking.total_amount for booking in offline_bookings)
    
    # Time-based analysis
    time_analysis = get_time_based_analysis(bookings)
    
    # Customer analysis
    customer_analysis = get_customer_analysis(bookings)
    
    # Performance metrics
    performance_metrics = get_unit_performance_metrics(unit, start_date, end_date)
    
    context = {
        'unit': unit,
        'turf': unit.turf,
        'date_range': date_range,
        'start_date': start_date,
        'end_date': end_date,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'bookings': bookings[:20],  # Recent bookings
        'offline_bookings': offline_bookings[:20],
        'time_analysis': time_analysis,
        'customer_analysis': customer_analysis,
        'performance_metrics': performance_metrics,
    }
    
    return render(request, 'booking/owner/unit_analytics_detail.html', context)

@login_required
@user_passes_test(is_owner)
def customer_analytics(request):
    """Customer analytics and insights"""
    turf_id = request.GET.get('turf_id')
    if not turf_id:
        # Get first turf if no selection
        turf = Turf.objects.filter(owner=request.user).first()
        if not turf:
            messages.warning(request, "You don't have any turfs yet.")
            return redirect('booking:owner_turf_form')
    else:
        turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    # Get all turfs for dropdown
    turfs = Turf.objects.filter(owner=request.user)
    
    # Get date range
    date_range = request.GET.get('date_range', '90')
    end_date = timezone.now().date()
    
    if date_range == '30':
        start_date = end_date - timedelta(days=30)
    elif date_range == '90':
        start_date = end_date - timedelta(days=90)
    elif date_range == '365':
        start_date = end_date - timedelta(days=365)
    else:
        start_date = end_date - timedelta(days=90)
    
    # Get customer analytics
    analytics_service = AdvancedAnalyticsService(turf_id=turf.id)
    customer_analytics = analytics_service.calculate_customer_analytics()
    
    # Get customer segments
    customer_segments = get_customer_segments(turf, start_date, end_date)
    
    # Get top customers
    top_customers = get_top_customers(turf, start_date, end_date, limit=50)
    
    # Get customer trends
    customer_trends = get_customer_trends(turf, start_date, end_date)
    
    # Get loyalty analysis
    loyalty_analysis = get_loyalty_analysis(turf, start_date, end_date)
    
    context = {
        'turf': turf,
        'turfs': turfs,
        'date_range': date_range,
        'start_date': start_date,
        'end_date': end_date,
        'customer_segments': customer_segments,
        'top_customers': top_customers,
        'customer_trends': customer_trends,
        'loyalty_analysis': loyalty_analysis,
    }
    
    return render(request, 'booking/owner/customer_analytics.html', context)

@login_required
@user_passes_test(is_owner)
def revenue_analytics(request):
    """Detailed revenue analytics"""
    turf_id = request.GET.get('turf_id')
    if not turf_id:
        turf = Turf.objects.filter(owner=request.user).first()
        if not turf:
            messages.warning(request, "You don't have any turfs yet.")
            return redirect('booking:owner_turf_form')
    else:
        turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    turfs = Turf.objects.filter(owner=request.user)
    
    # Get date range
    date_range = request.GET.get('date_range', '30')
    end_date = timezone.now().date()
    
    if date_range == '7':
        start_date = end_date - timedelta(days=7)
    elif date_range == '30':
        start_date = end_date - timedelta(days=30)
    elif date_range == '90':
        start_date = end_date - timedelta(days=90)
    else:
        start_date = end_date - timedelta(days=30)
    
    # Get revenue analytics
    analytics_service = AdvancedAnalyticsService(turf_id=turf.id)
    revenue_analytics = analytics_service.calculate_revenue_analytics()
    
    # Get revenue breakdown
    revenue_breakdown = get_revenue_breakdown(turf, start_date, end_date)
    
    # Get profit analysis
    profit_analysis = get_profit_analysis(turf, start_date, end_date)
    
    # Get payment method analysis
    payment_methods = get_payment_method_analysis(turf, start_date, end_date)
    
    # Get revenue trends
    revenue_trends = get_revenue_trends(turf, start_date, end_date)
    
    context = {
        'turf': turf,
        'turfs': turfs,
        'date_range': date_range,
        'start_date': start_date,
        'end_date': end_date,
        'revenue_breakdown': revenue_breakdown,
        'profit_analysis': profit_analysis,
        'payment_methods': payment_methods,
        'revenue_trends': revenue_trends,
    }
    
    return render(request, 'booking/owner/revenue_analytics.html', context)

@login_required
@user_passes_test(is_owner)
def generate_analytics_report(request):
    """Generate comprehensive analytics report"""
    if request.method == 'POST':
        turf_id = request.POST.get('turf_id')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        report_type = request.POST.get('report_type', 'custom')
        
        if not all([turf_id, start_date, end_date]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('booking:advanced_analytics_dashboard')
        
        turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
        
        # Convert dates
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Generate report
        analytics_service = AdvancedAnalyticsService(turf_id=turf_id)
        report = analytics_service.generate_comprehensive_report(
            turf_id, start_date, end_date, report_type
        )
        
        messages.success(request, f"Report generated successfully! Report ID: {report.id}")
        return redirect('booking:view_analytics_report', report_id=report.id)
    
    # GET request - show form
    turfs = Turf.objects.filter(owner=request.user)
    
    context = {
        'turfs': turfs,
    }
    
    return render(request, 'booking/owner/generate_report.html', context)

@login_required
@user_passes_test(is_owner)
def view_analytics_report(request, report_id):
    """View generated analytics report"""
    report = get_object_or_404(AnalyticsReport, id=report_id, turf__owner=request.user)
    
    context = {
        'report': report,
        'report_data': report.report_data,
        'charts_data': report.charts_data,
    }
    
    return render(request, 'booking/owner/analytics_report.html', context)

@login_required
@user_passes_test(is_owner)
def export_analytics_data(request):
    """Export analytics data to CSV/Excel"""
    turf_id = request.GET.get('turf_id')
    export_type = request.GET.get('export_type', 'csv')
    data_type = request.GET.get('data_type', 'bookings')
    
    if not turf_id:
        return JsonResponse({'error': 'Turf ID is required'}, status=400)
    
    turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    # Get date range
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    if export_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{turf.name}_analytics.csv"'
        
        writer = csv.writer(response)
        
        if data_type == 'bookings':
            bookings = Booking.objects.filter(
                slot__turf=turf,
                slot__date__range=[start_date, end_date],
                status=Booking.STATUS_PAID
            ).select_related('user', 'slot', 'slot__unit')
            
            writer.writerow(['Date', 'Customer', 'Unit', 'Time', 'Duration', 'Amount', 'Payment Type'])
            
            for booking in bookings:
                writer.writerow([
                    booking.slot.date,
                    booking.user.username,
                    booking.slot.unit.name if booking.slot.unit else 'General',
                    booking.slot.start_time,
                    booking.slot.duration,
                    booking.price,
                    'Online' if booking.payment else 'Offline'
                ])
        
        elif data_type == 'revenue':
            # Export revenue data
            daily_revenue = get_daily_revenue_data(turf, start_date, end_date)
            
            writer.writerow(['Date', 'Total Revenue', 'Online Payments', 'Venue Payments', 'Bookings Count'])
            
            for day_data in daily_revenue:
                writer.writerow([
                    day_data['date'],
                    day_data['total_revenue'],
                    day_data['online_payments'],
                    day_data['venue_payments'],
                    day_data['bookings_count']
                ])
        
        return response
    
    else:
        # Excel export (implement with openpyxl if needed)
        return JsonResponse({'error': 'Excel export not implemented yet'}, status=400)

# Helper functions

def calculate_summary_metrics(turf, start_date, end_date):
    """Calculate summary metrics for dashboard"""
    bookings = Booking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    )
    
    offline_bookings = OfflineBooking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    total_bookings = bookings.count() + offline_bookings.count()
    total_revenue = sum(booking.price for booking in bookings) + sum(booking.total_amount for booking in offline_bookings)
    
    # Calculate online vs venue payments
    online_payments = sum(booking.price for booking in bookings if booking.payment)
    venue_payments = sum(booking.total_amount for booking in offline_bookings) + sum(
        booking.payment.venue_amount for booking in bookings 
        if booking.payment and booking.payment.payment_type == 'advance'
    )
    
    # Calculate utilization
    total_slots = Slot.objects.filter(turf=turf, date__range=[start_date, end_date]).count()
    booked_slots = Slot.objects.filter(turf=turf, date__range=[start_date, end_date], is_booked=True).count()
    utilization_rate = (booked_slots / total_slots * 100) if total_slots > 0 else 0
    
    # Calculate profit (simplified)
    platform_fees = online_payments * Decimal('0.03')  # 3% platform fee
    net_profit = total_revenue - platform_fees
    profit_margin = (net_profit / total_revenue * 100) if total_revenue > 0 else 0
    
    # Unique customers
    unique_customers = len(set(booking.user.id for booking in bookings))
    
    return {
        'total_revenue': total_revenue,
        'total_bookings': total_bookings,
        'online_payments': online_payments,
        'venue_payments': venue_payments,
        'utilization_rate': utilization_rate,
        'net_profit': net_profit,
        'profit_margin': profit_margin,
        'unique_customers': unique_customers,
        'average_booking_value': total_revenue / total_bookings if total_bookings > 0 else 0,
    }

def get_top_customers(turf, start_date, end_date, limit=10):
    """Get top customers by spending"""
    bookings = Booking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    ).select_related('user')
    
    customer_spending = {}
    for booking in bookings:
        user_id = booking.user.id
        if user_id not in customer_spending:
            customer_spending[user_id] = {
                'user': booking.user,
                'total_spent': 0,
                'booking_count': 0
            }
        customer_spending[user_id]['total_spent'] += booking.price
        customer_spending[user_id]['booking_count'] += 1
    
    # Sort by total spent
    sorted_customers = sorted(
        customer_spending.values(),
        key=lambda x: x['total_spent'],
        reverse=True
    )
    
    return sorted_customers[:limit]

def get_unit_performance(turf, start_date, end_date):
    """Get unit performance metrics"""
    units = TurfUnit.objects.filter(turf=turf)
    unit_performance = []
    
    for unit in units:
        bookings = Booking.objects.filter(
            slot__unit=unit,
            slot__date__range=[start_date, end_date],
            status=Booking.STATUS_PAID
        )
        
        offline_bookings = OfflineBooking.objects.filter(
            slot__unit=unit,
            slot__date__range=[start_date, end_date],
            status=OfflineBooking.STATUS_CONFIRMED
        )
        
        total_bookings = bookings.count() + offline_bookings.count()
        total_revenue = sum(booking.price for booking in bookings) + sum(booking.total_amount for booking in offline_bookings)
        
        # Calculate utilization
        total_slots = Slot.objects.filter(unit=unit, date__range=[start_date, end_date]).count()
        utilization_rate = (total_bookings / total_slots * 100) if total_slots > 0 else 0
        
        unit_performance.append({
            'unit': unit,
            'total_bookings': total_bookings,
            'total_revenue': total_revenue,
            'utilization_rate': utilization_rate,
            'average_booking_value': total_revenue / total_bookings if total_bookings > 0 else 0,
        })
    
    return sorted(unit_performance, key=lambda x: x['total_revenue'], reverse=True)

def get_revenue_breakdown(turf, start_date, end_date):
    """Get revenue breakdown by different categories"""
    bookings = Booking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    ).select_related('slot')
    
    offline_bookings = OfflineBooking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=OfflineBooking.STATUS_CONFIRMED
    ).select_related('slot')
    
    # Revenue by payment type
    online_revenue = sum(booking.price for booking in bookings if booking.payment)
    venue_revenue = sum(booking.total_amount for booking in offline_bookings)
    
    # Revenue by time of day - include both online and offline bookings
    morning_revenue = Decimal('0')
    afternoon_revenue = Decimal('0')
    evening_revenue = Decimal('0')
    night_revenue = Decimal('0')
    
    # Calculate from online bookings
    for booking in bookings:
        if booking.slot and booking.slot.start_time:
            hour = booking.slot.start_time.hour
            if 6 <= hour < 12:
                morning_revenue += booking.price
            elif 12 <= hour < 18:
                afternoon_revenue += booking.price
            elif 18 <= hour < 22:
                evening_revenue += booking.price
            elif hour >= 22 or hour < 6:  # 22-23 or 0-5 (night period: 10PM-6AM)
                night_revenue += booking.price
    
    # Calculate from offline bookings
    for booking in offline_bookings:
        if booking.slot and booking.slot.start_time:
            hour = booking.slot.start_time.hour
            if 6 <= hour < 12:
                morning_revenue += booking.total_amount
            elif 12 <= hour < 18:
                afternoon_revenue += booking.total_amount
            elif 18 <= hour < 22:
                evening_revenue += booking.total_amount
            elif hour >= 22 or hour < 6:  # 22-23 or 0-5 (night period: 10PM-6AM)
                night_revenue += booking.total_amount
    
    return {
        'payment_types': {
            'online': online_revenue,
            'venue': venue_revenue,
        },
        'time_periods': {
            'morning': morning_revenue,
            'afternoon': afternoon_revenue,
            'evening': evening_revenue,
            'night': night_revenue,
        }
    }

def get_booking_trends(turf, start_date, end_date):
    """Get booking trends over time"""
    trends = []
    current_date = start_date
    
    while current_date <= end_date:
        daily_bookings = Booking.objects.filter(
            slot__turf=turf,
            slot__date=current_date,
            status=Booking.STATUS_PAID
        ).count()
        
        daily_offline = OfflineBooking.objects.filter(
            slot__turf=turf,
            slot__date=current_date,
            status=OfflineBooking.STATUS_CONFIRMED
        ).count()
        
        trends.append({
            'date': current_date,
            'bookings': daily_bookings + daily_offline,
            'online': daily_bookings,
            'offline': daily_offline,
        })
        
        current_date += timedelta(days=1)
    
    return trends

# Additional helper functions for specific analytics

def get_revenue_chart_data(turf, start_date, end_date):
    """Get revenue chart data"""
    trends = get_booking_trends(turf, start_date, end_date)
    
    return {
        'labels': [trend['date'].strftime('%Y-%m-%d') for trend in trends],
        'datasets': [{
            'label': 'Daily Revenue',
            'data': [float(trend['bookings'] * 1000) for trend in trends],  # Assuming average booking value
            'borderColor': 'rgb(75, 192, 192)',
            'backgroundColor': 'rgba(75, 192, 192, 0.2)',
        }]
    }

def get_bookings_chart_data(turf, start_date, end_date):
    """Get bookings chart data"""
    trends = get_booking_trends(turf, start_date, end_date)
    
    return {
        'labels': [trend['date'].strftime('%Y-%m-%d') for trend in trends],
        'datasets': [{
            'label': 'Daily Bookings',
            'data': [trend['bookings'] for trend in trends],
            'borderColor': 'rgb(255, 99, 132)',
            'backgroundColor': 'rgba(255, 99, 132, 0.2)',
        }]
    }

def get_utilization_chart_data(turf, start_date, end_date):
    """Get utilization chart data"""
    trends = get_booking_trends(turf, start_date, end_date)
    
    return {
        'labels': [trend['date'].strftime('%Y-%m-%d') for trend in trends],
        'datasets': [{
            'label': 'Utilization Rate (%)',
            'data': [trend['bookings'] * 10 for trend in trends],  # Simplified calculation
            'borderColor': 'rgb(54, 162, 235)',
            'backgroundColor': 'rgba(54, 162, 235, 0.2)',
        }]
    }

def get_units_chart_data(turf, start_date, end_date):
    """Get units performance chart data"""
    unit_performance = get_unit_performance(turf, start_date, end_date)
    
    return {
        'labels': [unit['unit'].name for unit in unit_performance],
        'datasets': [{
            'label': 'Revenue',
            'data': [float(unit['total_revenue']) for unit in unit_performance],
            'backgroundColor': [
                'rgba(255, 99, 132, 0.8)',
                'rgba(54, 162, 235, 0.8)',
                'rgba(255, 205, 86, 0.8)',
                'rgba(75, 192, 192, 0.8)',
                'rgba(153, 102, 255, 0.8)',
            ]
        }]
    }

def get_customers_chart_data(turf, start_date, end_date):
    """Get customers chart data"""
    top_customers = get_top_customers(turf, start_date, end_date, limit=10)
    
    return {
        'labels': [customer['user'].username for customer in top_customers],
        'datasets': [{
            'label': 'Total Spent',
            'data': [float(customer['total_spent']) for customer in top_customers],
            'backgroundColor': 'rgba(255, 159, 64, 0.8)',
        }]
    }

# Additional helper functions for detailed analytics

def get_time_based_analysis(bookings):
    """Get time-based analysis for bookings"""
    time_data = {
        'morning': 0,
        'afternoon': 0,
        'evening': 0,
        'night': 0
    }
    
    for booking in bookings:
        hour = booking.slot.start_time.hour
        if 6 <= hour < 12:
            time_data['morning'] += 1
        elif 12 <= hour < 18:
            time_data['afternoon'] += 1
        elif 18 <= hour < 22:
            time_data['evening'] += 1
        else:
            time_data['night'] += 1
    
    return time_data

def get_customer_analysis(bookings):
    """Get customer analysis for bookings"""
    customers = {}
    for booking in bookings:
        user_id = booking.user.id
        if user_id not in customers:
            customers[user_id] = {
                'user': booking.user,
                'bookings': 0,
                'total_spent': 0
            }
        customers[user_id]['bookings'] += 1
        customers[user_id]['total_spent'] += booking.price
    
    return customers

def get_unit_performance_metrics(unit, start_date, end_date):
    """Get performance metrics for a specific unit"""
    bookings = Booking.objects.filter(
        slot__unit=unit,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    )
    
    total_bookings = bookings.count()
    total_revenue = sum(booking.price for booking in bookings)
    
    # Calculate utilization
    total_slots = Slot.objects.filter(unit=unit, date__range=[start_date, end_date]).count()
    utilization_rate = (total_bookings / total_slots * 100) if total_slots > 0 else 0
    
    return {
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'utilization_rate': utilization_rate,
        'average_booking_value': total_revenue / total_bookings if total_bookings > 0 else 0,
    }

def get_customer_segments(turf, start_date, end_date):
    """Get customer segments"""
    bookings = Booking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    ).select_related('user')
    
    customer_data = {}
    for booking in bookings:
        user_id = booking.user.id
        if user_id not in customer_data:
            customer_data[user_id] = {
                'user': booking.user,
                'bookings': 0,
                'total_spent': 0,
                'first_booking': booking.created_at,
                'last_booking': booking.created_at
            }
        
        customer_data[user_id]['bookings'] += 1
        customer_data[user_id]['total_spent'] += booking.price
        customer_data[user_id]['last_booking'] = max(customer_data[user_id]['last_booking'], booking.created_at)
    
    # Segment customers
    segments = {
        'new': 0,
        'regular': 0,
        'vip': 0,
        'inactive': 0
    }
    
    for customer in customer_data.values():
        if customer['bookings'] == 1:
            segments['new'] += 1
        elif customer['bookings'] >= 5 or customer['total_spent'] >= 5000:
            segments['vip'] += 1
        elif customer['bookings'] >= 2:
            segments['regular'] += 1
        
        # Check if inactive (no booking in last 30 days)
        days_since_last = (timezone.now() - customer['last_booking']).days
        if days_since_last > 30:
            segments['inactive'] += 1
    
    return segments

def get_customer_trends(turf, start_date, end_date):
    """Get customer trends over time"""
    trends = []
    current_date = start_date
    
    while current_date <= end_date:
        daily_customers = Booking.objects.filter(
            slot__turf=turf,
            slot__date=current_date,
            status=Booking.STATUS_PAID
        ).values('user').distinct().count()
        
        trends.append({
            'date': current_date,
            'customers': daily_customers
        })
        
        current_date += timedelta(days=1)
    
    return trends

def get_loyalty_analysis(turf, start_date, end_date):
    """Get loyalty analysis"""
    bookings = Booking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    ).select_related('user')
    
    customer_loyalty = {}
    for booking in bookings:
        user_id = booking.user.id
        if user_id not in customer_loyalty:
            customer_loyalty[user_id] = {
                'user': booking.user,
                'bookings': 0,
                'total_spent': 0
            }
        customer_loyalty[user_id]['bookings'] += 1
        customer_loyalty[user_id]['total_spent'] += booking.price
    
    # Calculate loyalty metrics
    total_customers = len(customer_loyalty)
    repeat_customers = len([c for c in customer_loyalty.values() if c['bookings'] > 1])
    new_customers = total_customers - repeat_customers
    loyalty_rate = (repeat_customers / total_customers * 100) if total_customers > 0 else 0
    
    return {
        'total_customers': total_customers,
        'repeat_customers': repeat_customers,
        'new_customers': new_customers,
        'loyalty_rate': loyalty_rate,
        'average_bookings_per_customer': sum(c['bookings'] for c in customer_loyalty.values()) / total_customers if total_customers > 0 else 0
    }

def get_profit_analysis(turf, start_date, end_date):
    """Get profit analysis"""
    bookings = Booking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    )
    
    offline_bookings = OfflineBooking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    total_revenue = sum(booking.price for booking in bookings) + sum(booking.total_amount for booking in offline_bookings)
    
    # Calculate costs
    online_payments = sum(booking.price for booking in bookings if booking.payment)
    platform_fees = online_payments * Decimal('0.03')  # 3% platform fee
    payment_gateway_fees = online_payments * Decimal('0.02')  # 2% payment gateway fee
    
    total_costs = platform_fees + payment_gateway_fees
    net_profit = total_revenue - total_costs
    profit_margin = (net_profit / total_revenue * 100) if total_revenue > 0 else 0
    
    return {
        'total_revenue': total_revenue,
        'total_costs': total_costs,
        'net_profit': net_profit,
        'profit_margin': profit_margin,
        'platform_fees': platform_fees,
        'payment_gateway_fees': payment_gateway_fees,
    }

def get_payment_method_analysis(turf, start_date, end_date):
    """Get payment method analysis"""
    bookings = Booking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    )
    
    offline_bookings = OfflineBooking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    online_payments = sum(booking.price for booking in bookings if booking.payment)
    venue_payments = sum(booking.total_amount for booking in offline_bookings)
    
    total_payments = online_payments + venue_payments
    
    return {
        'online_payments': {
            'amount': online_payments,
            'percentage': (online_payments / total_payments * 100) if total_payments > 0 else 0
        },
        'venue_payments': {
            'amount': venue_payments,
            'percentage': (venue_payments / total_payments * 100) if total_payments > 0 else 0
        },
        'total_payments': total_payments
    }

def get_revenue_trends(turf, start_date, end_date):
    """Get revenue trends over time"""
    trends = []
    current_date = start_date
    
    while current_date <= end_date:
        daily_bookings = Booking.objects.filter(
            slot__turf=turf,
            slot__date=current_date,
            status=Booking.STATUS_PAID
        )
        
        daily_offline = OfflineBooking.objects.filter(
            slot__turf=turf,
            slot__date=current_date,
            status=OfflineBooking.STATUS_CONFIRMED
        )
        
        daily_revenue = sum(booking.price for booking in daily_bookings) + sum(booking.total_amount for booking in daily_offline)
        
        trends.append({
            'date': current_date,
            'revenue': daily_revenue
        })
        
        current_date += timedelta(days=1)
    
    return trends

def get_daily_revenue_data(turf, start_date, end_date):
    """Get daily revenue data for export"""
    trends = get_revenue_trends(turf, start_date, end_date)
    
    daily_data = []
    for trend in trends:
        daily_bookings = Booking.objects.filter(
            slot__turf=turf,
            slot__date=trend['date'],
            status=Booking.STATUS_PAID
        )
        
        daily_offline = OfflineBooking.objects.filter(
            slot__turf=turf,
            slot__date=trend['date'],
            status=OfflineBooking.STATUS_CONFIRMED
        )
        
        online_payments = sum(booking.price for booking in daily_bookings if booking.payment)
        venue_payments = sum(booking.total_amount for booking in daily_offline)
        
        daily_data.append({
            'date': trend['date'],
            'total_revenue': trend['revenue'],
            'online_payments': online_payments,
            'venue_payments': venue_payments,
            'bookings_count': daily_bookings.count() + daily_offline.count()
        })
    
    return daily_data

def calculate_summary_metrics(turf, start_date, end_date):
    """Calculate summary metrics for the analytics dashboard"""
    bookings = Booking.objects.filter(
        slot__turf=turf,
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    )
    
    offline_bookings = OfflineBooking.objects.filter(
        owner=turf.owner,
        created_at__date__range=[start_date, end_date],
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    # Calculate revenue correctly
    # Total revenue should be the sum of online_payments + venue_payments
    # We'll calculate this after processing all payments
    
    # Calculate online payments and venue payments correctly
    online_payments = Decimal('0.00')
    venue_payments = Decimal('0.00')
    
    # Process online bookings
    for booking in bookings:
        if booking.payment:
            if booking.payment.payment_type == 'full':
                # Full payment made online - all goes to BookNJoy
                online_payments += booking.payment.amount
            elif booking.payment.payment_type == 'advance':
                # Advance payment - part online, part at venue
                online_payments += booking.payment.advance_amount
                venue_payments += booking.payment.venue_amount if booking.payment.venue_amount else Decimal('0.00')
    
    # Process offline bookings
    for booking in offline_bookings:
        online_payments += booking.online_payment if booking.online_payment else Decimal('0.00')
        venue_payments += booking.venue_payment if booking.venue_payment else Decimal('0.00')
    
    # Total revenue = online payments + venue payments (this ensures they add up correctly)
    total_revenue = online_payments + venue_payments
    
    # Calculate other metrics
    total_bookings = bookings.count() + offline_bookings.count()
    average_booking_value = total_revenue / total_bookings if total_bookings > 0 else 0
    
    # Calculate unique customers
    unique_customers = bookings.values('user').distinct().count()
    
    # Calculate utilization
    total_slots = Slot.objects.filter(turf=turf, date__range=[start_date, end_date]).count()
    utilization_rate = (total_bookings / total_slots * 100) if total_slots > 0 else 0
    
    return {
        'total_revenue': total_revenue,
        'online_payments': online_payments,
        'venue_payments': venue_payments,
        'total_bookings': total_bookings,
        'unique_customers': unique_customers,
        'average_booking_value': average_booking_value,
        'utilization_rate': utilization_rate,
    }

def get_top_customers(turf, start_date, end_date):
    """Get top customers by booking count"""
    from django.db.models import Count, Sum
    
    # Get bookings for the turf first, then get unique users
    bookings = Booking.objects.filter(
        slot__turf=turf,
        created_at__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    ).select_related('user')
    
    # Group by user and calculate metrics
    user_stats = {}
    for booking in bookings:
        user = booking.user
        if user.id not in user_stats:
            user_stats[user.id] = {
                'user': user,
                'booking_count': 0,
                'total_spent': Decimal('0.00')
            }
        user_stats[user.id]['booking_count'] += 1
        user_stats[user.id]['total_spent'] += booking.price
    
    # Sort by booking count and return top 5
    sorted_users = sorted(user_stats.values(), key=lambda x: x['booking_count'], reverse=True)[:5]
    
    return sorted_users

def get_unit_performance(turf, start_date, end_date):
    """Get unit performance data"""
    units = TurfUnit.objects.filter(turf=turf)
    performance_data = []
    
    for unit in units:
        bookings = Booking.objects.filter(
            slot__unit=unit,
            slot__date__range=[start_date, end_date],
            status=Booking.STATUS_PAID
        )
        
        total_revenue = sum(booking.price for booking in bookings)
        booking_count = bookings.count()
        
        performance_data.append({
            'unit': unit,
            'total_revenue': total_revenue,
            'booking_count': booking_count,
            'utilization_rate': min(100, booking_count * 10)  # Simple calculation
        })
    
    return performance_data

def get_daily_data(turf, start_date, end_date):
    """Get daily data for charts including profit data"""
    from datetime import timedelta
    
    dates = []
    revenue_data = []
    bookings_data = []
    profit_data = []  # Owner's profit (venue payments)
    online_payments_data = []  # Online payments
    
    current_date = start_date
    while current_date <= end_date:
        # Online bookings
        daily_bookings = Booking.objects.filter(
            slot__turf=turf,
            slot__date=current_date,
            status=Booking.STATUS_PAID
        ).select_related('payment')
        
        # Offline bookings
        daily_offline_bookings = OfflineBooking.objects.filter(
            slot__turf=turf,
            slot__date=current_date,
            status=OfflineBooking.STATUS_CONFIRMED
        )
        
        # Calculate daily revenue
        daily_revenue = sum(booking.price for booking in daily_bookings)
        daily_revenue += sum(booking.total_amount for booking in daily_offline_bookings)
        
        # Calculate daily online payments
        daily_online = Decimal('0')
        for booking in daily_bookings:
            if booking.payment:
                if booking.payment.payment_type == 'full':
                    daily_online += booking.payment.amount
                elif booking.payment.payment_type == 'advance':
                    daily_online += booking.payment.advance_amount
        daily_online += sum(booking.online_payment for booking in daily_offline_bookings if booking.online_payment)
        
        # Calculate daily venue payments (owner's profit)
        daily_venue = Decimal('0')
        for booking in daily_bookings:
            if booking.payment and booking.payment.payment_type == 'advance':
                daily_venue += booking.payment.venue_amount if booking.payment.venue_amount else Decimal('0')
        daily_venue += sum(booking.venue_payment for booking in daily_offline_bookings if booking.venue_payment)
        
        daily_count = daily_bookings.count() + daily_offline_bookings.count()
        
        dates.append(current_date.strftime('%Y-%m-%d'))
        revenue_data.append(float(daily_revenue))
        bookings_data.append(daily_count)
        profit_data.append(float(daily_venue))
        online_payments_data.append(float(daily_online))
        
        current_date += timedelta(days=1)
    
    return {
        'dates': dates,
        'revenue': revenue_data,
        'bookings': bookings_data,
        'profit': profit_data,
        'online_payments': online_payments_data
    }

def calculate_system_metrics(start_date, end_date):
    """Calculate system-wide metrics for admin dashboard"""
    # Get all bookings in date range
    bookings = Booking.objects.filter(
        slot__date__range=[start_date, end_date],
        status=Booking.STATUS_PAID
    )
    
    offline_bookings = OfflineBooking.objects.filter(
        created_at__date__range=[start_date, end_date],
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    # Calculate system-wide revenue
    total_revenue = Decimal('0.00')
    online_payments = Decimal('0.00')
    venue_payments = Decimal('0.00')
    
    for booking in bookings:
        if booking.payment:
            if booking.payment.payment_type == 'full':
                online_payments += booking.payment.amount
            elif booking.payment.payment_type == 'advance':
                online_payments += booking.payment.advance_amount
                venue_payments += booking.payment.venue_amount if booking.payment.venue_amount else Decimal('0.00')
    
    for booking in offline_bookings:
        online_payments += booking.online_payment if booking.online_payment else Decimal('0.00')
        venue_payments += booking.venue_payment if booking.venue_payment else Decimal('0.00')
    
    total_revenue = online_payments + venue_payments
    
    # Calculate other metrics
    total_bookings = bookings.count() + offline_bookings.count()
    unique_customers = bookings.values('user').distinct().count()
    total_turfs = Turf.objects.count()
    active_turfs = Turf.objects.count()  # All turfs are considered active
    
    # Calculate platform revenue (online payments)
    platform_revenue = online_payments
    
    return {
        'total_revenue': total_revenue,
        'online_payments': online_payments,
        'venue_payments': venue_payments,
        'platform_revenue': platform_revenue,
        'owner_revenue': venue_payments,  # Owner revenue is the venue payments
        'total_bookings': total_bookings,
        'unique_customers': unique_customers,
        'total_turfs': total_turfs,
        'active_turfs': active_turfs,
        'average_booking_value': total_revenue / total_bookings if total_bookings > 0 else 0,
    }

def get_system_daily_data(start_date, end_date):
    """Get system-wide daily data for charts"""
    from datetime import timedelta
    
    dates = []
    revenue_data = []
    bookings_data = []
    
    current_date = start_date
    while current_date <= end_date:
        daily_bookings = Booking.objects.filter(
            slot__date=current_date,
            status=Booking.STATUS_PAID
        )
        
        daily_revenue = sum(booking.price for booking in daily_bookings)
        daily_count = daily_bookings.count()
        
        dates.append(current_date.strftime('%Y-%m-%d'))
        revenue_data.append(float(daily_revenue))
        bookings_data.append(daily_count)
        
        current_date += timedelta(days=1)
    
    return {
        'dates': dates,
        'revenue': revenue_data,
        'bookings': bookings_data
    }

def get_all_turf_performance(start_date, end_date):
    """Get performance data for all turfs"""
    turfs = Turf.objects.all()
    performance_data = []
    
    for turf in turfs:
        bookings = Booking.objects.filter(
            slot__turf=turf,
            slot__date__range=[start_date, end_date],
            status=Booking.STATUS_PAID
        )
        
        total_revenue = sum(booking.price for booking in bookings)
        booking_count = bookings.count()
        unique_customers = bookings.values('user').distinct().count()
        
        performance_data.append({
            'turf': turf,
            'revenue': total_revenue,
            'bookings': booking_count,
            'total_revenue': total_revenue,
            'booking_count': booking_count,
            'unique_customers': unique_customers,
            'average_booking_value': total_revenue / booking_count if booking_count > 0 else 0,
        })
    
    return sorted(performance_data, key=lambda x: x['total_revenue'], reverse=True)

def get_top_performing_turfs(start_date, end_date):
    """Get top performing turfs by revenue"""
    turf_performance = get_all_turf_performance(start_date, end_date)
    return turf_performance[:5]

def get_owner_performance(start_date, end_date):
    """Get performance data by owner"""
    from django.db.models import Sum, Count
    
    owners = User.objects.filter(owned_turfs__isnull=False).annotate(
        total_revenue=Sum('owned_turfs__slots__bookings__price', 
                         filter=Q(owned_turfs__slots__bookings__status=Booking.STATUS_PAID,
                                owned_turfs__slots__bookings__slot__date__range=[start_date, end_date])),
        total_bookings=Count('owned_turfs__slots__bookings',
                           filter=Q(owned_turfs__slots__bookings__status=Booking.STATUS_PAID,
                                  owned_turfs__slots__bookings__slot__date__range=[start_date, end_date])),
        turf_count=Count('owned_turfs', distinct=True)
    ).order_by('-total_revenue')
    
    return owners

def get_revenue_trends_by_turf(start_date, end_date):
    """Get revenue trends for each turf"""
    turfs = Turf.objects.all()
    trends_data = {}
    
    for turf in turfs:
        daily_data = get_daily_data(turf, start_date, end_date)
        trends_data[turf.name] = {
            'dates': daily_data['dates'],
            'revenue': daily_data['revenue']
        }
    
    return trends_data

@login_required
def admin_advanced_analytics_dashboard(request):
    """Advanced analytics dashboard for admin - shows all turfs with same features as owner analytics"""
    # Check if user is staff/admin
    if not request.user.is_staff:
        messages.error(request, "You must be an admin to access this page.")
        return redirect('booking:admin_home')
    
    # Get all turfs for admin
    all_turfs = Turf.objects.all().order_by('name')
    
    # Get selected turf or default to first turf
    selected_turf_id = request.GET.get('turf_id')
    if selected_turf_id:
        try:
            selected_turf = Turf.objects.get(id=selected_turf_id)
        except Turf.DoesNotExist:
            selected_turf = all_turfs.first()
    else:
        selected_turf = all_turfs.first()
    
    # Get date range
    date_range = request.GET.get('date_range', '30')
    end_date = timezone.now().date()
    
    if date_range == '7':
        start_date = end_date - timedelta(days=7)
    elif date_range == '30':
        start_date = end_date - timedelta(days=30)
    elif date_range == '90':
        start_date = end_date - timedelta(days=90)
    elif date_range == '365':
        start_date = end_date - timedelta(days=365)
    else:
        start_date = end_date - timedelta(days=30)
    
    # Calculate system-wide metrics
    system_metrics = calculate_system_metrics(start_date, end_date)
    
    # Calculate selected turf metrics (if turf is selected)
    turf_metrics = {}
    if selected_turf:
        turf_metrics = calculate_summary_metrics(selected_turf, start_date, end_date)
    
    # Get system-wide data
    system_data = get_system_daily_data(start_date, end_date)
    
    # Get turf performance comparison
    turf_performance_raw = get_all_turf_performance(start_date, end_date)
    
    # Transform turf performance data for charts
    turf_performance = {
        'labels': [turf['turf'].name for turf in turf_performance_raw[:6]],  # Top 6 turfs
        'data': [float(turf['total_revenue']) for turf in turf_performance_raw[:6]]
    }
    
    # Get top performing turfs
    top_turfs = turf_performance_raw[:5]
    
    # Get recent bookings across all turfs
    recent_bookings = Booking.objects.filter(
        created_at__gte=start_date
    ).select_related('user', 'slot', 'slot__turf', 'slot__unit').order_by('-created_at')[:20]
    
    # Get owner performance
    owner_performance = get_owner_performance(start_date, end_date)
    
    # Get revenue trends by turf
    revenue_trends = get_revenue_trends_by_turf(start_date, end_date)
    
    context = {
        'all_turfs': all_turfs,
        'selected_turf': selected_turf,
        'date_range': date_range,
        'start_date': start_date,
        'end_date': end_date,
        'system_metrics': system_metrics,
        'turf_metrics': turf_metrics,
        'system_data': system_data,
        'turf_performance': turf_performance,
        'turf_performance_raw': turf_performance_raw,
        'top_turfs': top_turfs,
        'recent_bookings': recent_bookings,
        'owner_performance': owner_performance,
        'revenue_trends': revenue_trends,
    }
    
    return render(request, 'booking/admin/admin_advanced_analytics_dashboard.html', context)
