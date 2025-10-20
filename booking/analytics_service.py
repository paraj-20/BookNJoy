# booking/analytics_service.py
from django.db.models import Sum, Count, Avg, Q, F, Max, Min
from django.utils import timezone
from django.contrib.auth.models import User
from datetime import datetime, timedelta, date
from decimal import Decimal
import json
from .models import (
    Turf, TurfUnit, Booking, OfflineBooking, Slot, Payment
)
from .models_analytics import (
    BusinessAnalytics, UnitAnalytics, CustomerAnalytics, 
    RevenueAnalytics, PerformanceMetrics, AnalyticsReport
)

class AdvancedAnalyticsService:
    """Comprehensive analytics service for business insights"""
    
    def __init__(self, turf_id=None, owner=None):
        self.turf_id = turf_id
        self.owner = owner
        if turf_id:
            self.turf = Turf.objects.get(id=turf_id)
        elif owner:
            self.turfs = Turf.objects.filter(owner=owner)
        else:
            self.turfs = Turf.objects.all()
    
    def calculate_daily_analytics(self, target_date=None):
        """Calculate comprehensive daily analytics"""
        if not target_date:
            target_date = timezone.now().date()
        
        analytics_data = {}
        
        for turf in self.turfs:
            # Get all bookings for the day
            bookings = Booking.objects.filter(
                slot__turf=turf,
                slot__date=target_date,
                status=Booking.STATUS_PAID
            ).select_related('slot', 'slot__unit', 'payment')
            
            offline_bookings = OfflineBooking.objects.filter(
                slot__turf=turf,
                slot__date=target_date,
                status=OfflineBooking.STATUS_CONFIRMED
            ).select_related('slot', 'slot__unit')
            
            # Revenue Calculations
            total_revenue = Decimal('0')
            online_payments = Decimal('0')
            venue_payments = Decimal('0')
            advance_payments = Decimal('0')
            
            # Online bookings revenue
            for booking in bookings:
                total_revenue += booking.price
                if booking.payment:
                    if booking.payment.payment_type == 'full':
                        online_payments += booking.price
                    elif booking.payment.payment_type == 'advance':
                        advance_payments += booking.payment.advance_amount
                        venue_payments += booking.payment.venue_amount
            
            # Offline bookings revenue
            for booking in offline_bookings:
                total_revenue += booking.total_amount
                online_payments += booking.online_payment
                venue_payments += booking.venue_payment
            
            # Booking counts
            total_bookings = bookings.count() + offline_bookings.count()
            confirmed_bookings = total_bookings
            cancelled_bookings = Booking.objects.filter(
                slot__turf=turf,
                slot__date=target_date,
                status=Booking.STATUS_CANCELLED
            ).count()
            
            # Slot utilization
            total_slots = Slot.objects.filter(turf=turf, date=target_date).count()
            booked_slots = Slot.objects.filter(
                turf=turf, 
                date=target_date, 
                is_booked=True
            ).count()
            
            utilization_rate = (booked_slots / total_slots * 100) if total_slots > 0 else 0
            
            # Customer analytics
            unique_customers = set()
            repeat_customers = 0
            
            for booking in bookings:
                unique_customers.add(booking.user.id)
                # Check if customer has previous bookings
                prev_bookings = Booking.objects.filter(
                    user=booking.user,
                    slot__turf=turf,
                    created_at__lt=booking.created_at
                ).count()
                if prev_bookings > 0:
                    repeat_customers += 1
            
            for booking in offline_bookings:
                # For offline bookings, we can't track repeat customers easily
                pass
            
            # Profit calculations
            platform_fees = online_payments * Decimal('0.03')  # 3% platform fee
            payment_gateway_fees = online_payments * Decimal('0.02')  # 2% payment gateway fee
            total_costs = platform_fees + payment_gateway_fees
            net_profit = total_revenue - total_costs
            profit_margin = (net_profit / total_revenue * 100) if total_revenue > 0 else 0
            
            # Average booking value
            avg_booking_value = total_revenue / total_bookings if total_bookings > 0 else 0
            
            # Peak hours analysis
            peak_hours_data = self._analyze_peak_hours(turf, target_date)
            
            # Popular units analysis
            popular_units = self._analyze_popular_units(turf, target_date)
            
            # Create or update analytics record
            analytics, created = BusinessAnalytics.objects.update_or_create(
                turf=turf,
                date=target_date,
                defaults={
                    'total_revenue': total_revenue,
                    'online_payments': online_payments,
                    'venue_payments': venue_payments,
                    'advance_payments': advance_payments,
                    'total_bookings': total_bookings,
                    'confirmed_bookings': confirmed_bookings,
                    'cancelled_bookings': cancelled_bookings,
                    'total_slots_available': total_slots,
                    'slots_booked': booked_slots,
                    'utilization_rate': utilization_rate,
                    'unique_customers': len(unique_customers),
                    'repeat_customers': repeat_customers,
                    'new_customers': max(0, len(unique_customers) - repeat_customers),
                    'gross_profit': total_revenue,
                    'net_profit': net_profit,
                    'profit_margin': profit_margin,
                    'average_booking_value': avg_booking_value,
                    'peak_hours_data': peak_hours_data,
                    'popular_units': popular_units,
                }
            )
            
            analytics_data[turf.id] = analytics
        
        return analytics_data
    
    def calculate_unit_analytics(self, target_date=None):
        """Calculate unit-wise analytics"""
        if not target_date:
            target_date = timezone.now().date()
        
        unit_analytics = {}
        
        for turf in self.turfs:
            units = TurfUnit.objects.filter(turf=turf)
            
            for unit in units:
                # Get bookings for this unit
                bookings = Booking.objects.filter(
                    slot__unit=unit,
                    slot__date=target_date,
                    status=Booking.STATUS_PAID
                ).select_related('slot')
                
                offline_bookings = OfflineBooking.objects.filter(
                    slot__unit=unit,
                    slot__date=target_date,
                    status=OfflineBooking.STATUS_CONFIRMED
                ).select_related('slot')
                
                # Calculate metrics
                total_bookings = bookings.count() + offline_bookings.count()
                total_revenue = sum(booking.price for booking in bookings) + \
                              sum(booking.total_amount for booking in offline_bookings)
                
                # Time-based analysis
                morning_bookings = bookings.filter(slot__start_time__hour__gte=6, slot__start_time__hour__lt=12).count()
                afternoon_bookings = bookings.filter(slot__start_time__hour__gte=12, slot__start_time__hour__lt=18).count()
                evening_bookings = bookings.filter(slot__start_time__hour__gte=18, slot__start_time__hour__lt=22).count()
                night_bookings = bookings.filter(slot__start_time__hour__gte=22).count()
                
                # Revenue by time
                morning_revenue = sum(
                    booking.price for booking in bookings 
                    if 6 <= booking.slot.start_time.hour < 12
                )
                afternoon_revenue = sum(
                    booking.price for booking in bookings 
                    if 12 <= booking.slot.start_time.hour < 18
                )
                evening_revenue = sum(
                    booking.price for booking in bookings 
                    if 18 <= booking.slot.start_time.hour < 22
                )
                night_revenue = sum(
                    booking.price for booking in bookings 
                    if booking.slot.start_time.hour >= 22
                )
                
                # Customer analytics
                unique_customers = len(set(booking.user.id for booking in bookings))
                repeat_customers = sum(
                    1 for booking in bookings 
                    if Booking.objects.filter(
                        user=booking.user, 
                        slot__unit=unit,
                        created_at__lt=booking.created_at
                    ).exists()
                )
                
                # Performance metrics
                total_slots = Slot.objects.filter(unit=unit, date=target_date).count()
                utilization_rate = (total_bookings / total_slots * 100) if total_slots > 0 else 0
                
                avg_duration = sum(
                    booking.slot.duration for booking in bookings
                ) / total_bookings if total_bookings > 0 else 0
                
                # Determine peak hour
                time_revenues = {
                    'morning': morning_revenue,
                    'afternoon': afternoon_revenue,
                    'evening': evening_revenue,
                    'night': night_revenue
                }
                peak_hour = max(time_revenues, key=time_revenues.get) if time_revenues else 'morning'
                
                revenue_per_hour = total_revenue / 24  # Assuming 24-hour operation
                
                # Create or update unit analytics
                analytics, created = UnitAnalytics.objects.update_or_create(
                    unit=unit,
                    date=target_date,
                    defaults={
                        'total_bookings': total_bookings,
                        'total_revenue': total_revenue,
                        'utilization_rate': utilization_rate,
                        'morning_bookings': morning_bookings,
                        'afternoon_bookings': afternoon_bookings,
                        'evening_bookings': evening_bookings,
                        'night_bookings': night_bookings,
                        'morning_revenue': morning_revenue,
                        'afternoon_revenue': afternoon_revenue,
                        'evening_revenue': evening_revenue,
                        'night_revenue': night_revenue,
                        'unique_customers': unique_customers,
                        'repeat_customers': repeat_customers,
                        'average_booking_duration': avg_duration,
                        'peak_hour': peak_hour,
                        'revenue_per_hour': revenue_per_hour,
                    }
                )
                
                unit_analytics[unit.id] = analytics
        
        return unit_analytics
    
    def calculate_customer_analytics(self):
        """Calculate customer behavior and loyalty analytics"""
        customer_analytics = {}
        
        for turf in self.turfs:
            # Get all customers for this turf
            bookings = Booking.objects.filter(slot__turf=turf).select_related('user')
            customers = set(booking.user for booking in bookings)
            
            for customer in customers:
                bookings = Booking.objects.filter(
                    user=customer,
                    slot__turf=turf,
                    status=Booking.STATUS_PAID
                ).order_by('created_at')
                
                if not bookings.exists():
                    continue
                
                total_bookings = bookings.count()
                total_spent = sum(booking.price for booking in bookings)
                first_booking = bookings.first()
                last_booking = bookings.last()
                
                # Calculate loyalty score (0-100)
                loyalty_score = self._calculate_loyalty_score(customer, turf, bookings)
                
                # Customer lifetime value
                clv = total_spent
                
                # Average booking value
                avg_booking_value = total_spent / total_bookings
                
                # Preferred time slots
                preferred_times = self._get_preferred_time_slots(bookings)
                
                # Preferred units
                preferred_units = self._get_preferred_units(bookings)
                
                # Booking frequency
                if total_bookings > 1:
                    days_diff = (last_booking.created_at - first_booking.created_at).days
                    booking_frequency = days_diff / (total_bookings - 1)
                else:
                    booking_frequency = 0
                
                # Customer status
                last_booking_date = last_booking.created_at.date()
                days_since_last_booking = (timezone.now().date() - last_booking_date).days
                
                if days_since_last_booking <= 30:
                    status = 'active'
                elif days_since_last_booking <= 90:
                    status = 'inactive'
                else:
                    status = 'dormant'
                
                # VIP status based on spending
                if total_spent > 10000:  # Rs 10,000+
                    status = 'vip'
                
                is_repeat = total_bookings > 1
                
                # Create or update customer analytics
                analytics, created = CustomerAnalytics.objects.update_or_create(
                    turf=turf,
                    customer=customer,
                    defaults={
                        'total_bookings': total_bookings,
                        'total_spent': total_spent,
                        'first_booking_date': first_booking.created_at,
                        'last_booking_date': last_booking.created_at,
                        'loyalty_score': loyalty_score,
                        'customer_lifetime_value': clv,
                        'average_booking_value': avg_booking_value,
                        'preferred_time_slots': preferred_times,
                        'preferred_units': preferred_units,
                        'booking_frequency_days': booking_frequency,
                        'customer_status': status,
                        'is_repeat_customer': is_repeat,
                    }
                )
                
                customer_analytics[customer.id] = analytics
        
        return customer_analytics
    
    def calculate_revenue_analytics(self, target_date=None):
        """Calculate detailed revenue analytics"""
        if not target_date:
            target_date = timezone.now().date()
        
        revenue_analytics = {}
        
        for turf in self.turfs:
            # Get all revenue for the day
            bookings = Booking.objects.filter(
                slot__turf=turf,
                slot__date=target_date,
                status=Booking.STATUS_PAID
            ).select_related('payment')
            
            offline_bookings = OfflineBooking.objects.filter(
                slot__turf=turf,
                slot__date=target_date,
                status=OfflineBooking.STATUS_CONFIRMED
            )
            
            # Revenue streams
            booking_revenue = sum(booking.price for booking in bookings)
            advance_payment_revenue = sum(
                booking.payment.advance_amount for booking in bookings 
                if booking.payment and booking.payment.payment_type == 'advance'
            )
            venue_payment_revenue = sum(
                booking.payment.venue_amount for booking in bookings 
                if booking.payment and booking.payment.payment_type == 'advance'
            ) + sum(booking.venue_payment for booking in offline_bookings)
            
            # Payment methods
            online_payments = sum(
                booking.price for booking in bookings 
                if booking.payment and booking.payment.payment_type == 'full'
            ) + sum(booking.online_payment for booking in offline_bookings)
            
            cash_payments = venue_payment_revenue
            wallet_payments = Decimal('0')  # Implement when wallet is added
            
            # Cost analysis
            platform_fees = online_payments * Decimal('0.03')  # 3% platform fee
            payment_gateway_fees = online_payments * Decimal('0.02')  # 2% payment gateway fee
            operational_costs = Decimal('0')  # Add operational costs calculation
            
            # Profit calculations
            gross_revenue = booking_revenue + sum(booking.total_amount for booking in offline_bookings)
            total_costs = platform_fees + payment_gateway_fees + operational_costs
            net_profit = gross_revenue - total_costs
            profit_margin = (net_profit / gross_revenue * 100) if gross_revenue > 0 else 0
            
            # Additional metrics
            total_transactions = bookings.count() + offline_bookings.count()
            avg_transaction_value = gross_revenue / total_transactions if total_transactions > 0 else 0
            
            refunds = Decimal('0')  # Implement refund tracking
            discounts_given = Decimal('0')  # Implement discount tracking
            
            # Create or update revenue analytics
            analytics, created = RevenueAnalytics.objects.update_or_create(
                turf=turf,
                date=target_date,
                defaults={
                    'booking_revenue': booking_revenue,
                    'advance_payment_revenue': advance_payment_revenue,
                    'venue_payment_revenue': venue_payment_revenue,
                    'online_payments': online_payments,
                    'cash_payments': cash_payments,
                    'wallet_payments': wallet_payments,
                    'platform_fees': platform_fees,
                    'payment_gateway_fees': payment_gateway_fees,
                    'operational_costs': operational_costs,
                    'gross_revenue': gross_revenue,
                    'total_costs': total_costs,
                    'net_profit': net_profit,
                    'profit_margin': profit_margin,
                    'average_transaction_value': avg_transaction_value,
                    'refunds': refunds,
                    'discounts_given': discounts_given,
                }
            )
            
            revenue_analytics[turf.id] = analytics
        
        return revenue_analytics
    
    def generate_performance_metrics(self, period_type='monthly'):
        """Generate performance metrics for different periods"""
        metrics = {}
        
        for turf in self.turfs:
            if period_type == 'daily':
                period_start = timezone.now().date()
                period_end = period_start
            elif period_type == 'weekly':
                period_start = timezone.now().date() - timedelta(days=7)
                period_end = timezone.now().date()
            elif period_type == 'monthly':
                period_start = timezone.now().date().replace(day=1)
                period_end = timezone.now().date()
            elif period_type == 'yearly':
                period_start = timezone.now().date().replace(month=1, day=1)
                period_end = timezone.now().date()
            
            # Current period data
            current_bookings = Booking.objects.filter(
                slot__turf=turf,
                slot__date__range=[period_start, period_end],
                status=Booking.STATUS_PAID
            )
            
            current_revenue = sum(booking.price for booking in current_bookings)
            current_customers = len(set(booking.user.id for booking in current_bookings))
            
            # Previous period data
            period_duration = (period_end - period_start).days
            prev_period_start = period_start - timedelta(days=period_duration)
            prev_period_end = period_start - timedelta(days=1)
            
            prev_bookings = Booking.objects.filter(
                slot__turf=turf,
                slot__date__range=[prev_period_start, prev_period_end],
                status=Booking.STATUS_PAID
            )
            
            prev_revenue = sum(booking.price for booking in prev_bookings)
            prev_customers = len(set(booking.user.id for booking in prev_bookings))
            
            # Calculate growth rates
            revenue_growth = ((current_revenue - prev_revenue) / prev_revenue * 100) if prev_revenue > 0 else 0
            booking_growth = ((current_bookings.count() - prev_bookings.count()) / prev_bookings.count() * 100) if prev_bookings.count() > 0 else 0
            customer_growth = ((current_customers - prev_customers) / prev_customers * 100) if prev_customers > 0 else 0
            
            # Efficiency metrics
            total_slots = Slot.objects.filter(
                turf=turf,
                date__range=[period_start, period_end]
            ).count()
            
            revenue_per_slot = current_revenue / total_slots if total_slots > 0 else 0
            revenue_per_customer = current_revenue / current_customers if current_customers > 0 else 0
            
            # Customer retention (simplified)
            returning_customers = len(set(
                booking.user.id for booking in current_bookings
                if Booking.objects.filter(
                    user=booking.user,
                    slot__turf=turf,
                    slot__date__lt=period_start
                ).exists()
            ))
            
            customer_retention_rate = (returning_customers / current_customers * 100) if current_customers > 0 else 0
            
            # Create performance metrics
            performance, created = PerformanceMetrics.objects.update_or_create(
                turf=turf,
                period_type=period_type,
                period_start=period_start,
                defaults={
                    'period_end': period_end,
                    'revenue_growth': revenue_growth,
                    'booking_growth': booking_growth,
                    'customer_growth': customer_growth,
                    'utilization_growth': 0,  # Calculate separately
                    'revenue_per_slot': revenue_per_slot,
                    'revenue_per_customer': revenue_per_customer,
                    'customer_retention_rate': customer_retention_rate,
                    'previous_period_revenue': prev_revenue,
                    'previous_period_bookings': prev_bookings.count(),
                    'previous_period_customers': prev_customers,
                }
            )
            
            metrics[turf.id] = performance
        
        return metrics
    
    def _analyze_peak_hours(self, turf, target_date):
        """Analyze peak booking hours"""
        bookings = Booking.objects.filter(
            slot__turf=turf,
            slot__date=target_date,
            status=Booking.STATUS_PAID
        )
        
        hourly_data = {}
        for booking in bookings:
            hour = booking.slot.start_time.hour
            hourly_data[hour] = hourly_data.get(hour, 0) + 1
        
        return hourly_data
    
    def _analyze_popular_units(self, turf, target_date):
        """Analyze most popular units"""
        bookings = Booking.objects.filter(
            slot__turf=turf,
            slot__date=target_date,
            status=Booking.STATUS_PAID
        ).select_related('slot__unit')
        
        unit_data = {}
        for booking in bookings:
            unit_name = booking.slot.unit.name if booking.slot.unit else 'General'
            unit_data[unit_name] = unit_data.get(unit_name, 0) + 1
        
        return unit_data
    
    def _calculate_loyalty_score(self, customer, turf, bookings):
        """Calculate customer loyalty score (0-100)"""
        score = 0
        
        # Booking frequency (40 points)
        total_bookings = bookings.count()
        if total_bookings >= 10:
            score += 40
        elif total_bookings >= 5:
            score += 30
        elif total_bookings >= 3:
            score += 20
        elif total_bookings >= 2:
            score += 10
        
        # Spending amount (30 points)
        total_spent = sum(booking.price for booking in bookings)
        if total_spent >= 5000:
            score += 30
        elif total_spent >= 2000:
            score += 20
        elif total_spent >= 1000:
            score += 10
        
        # Recency (20 points)
        last_booking = bookings.last()
        days_since_last = (timezone.now().date() - last_booking.created_at.date()).days
        if days_since_last <= 7:
            score += 20
        elif days_since_last <= 30:
            score += 15
        elif days_since_last <= 90:
            score += 10
        
        # Consistency (10 points)
        if total_bookings > 1:
            booking_dates = [booking.created_at.date() for booking in bookings]
            avg_gap = sum(
                (booking_dates[i+1] - booking_dates[i]).days 
                for i in range(len(booking_dates)-1)
            ) / (len(booking_dates)-1)
            
            if avg_gap <= 30:
                score += 10
            elif avg_gap <= 60:
                score += 5
        
        return min(score, 100)
    
    def _get_preferred_time_slots(self, bookings):
        """Get customer's preferred time slots"""
        time_slots = {}
        for booking in bookings:
            hour = booking.slot.start_time.hour
            if 6 <= hour < 12:
                time_slots['morning'] = time_slots.get('morning', 0) + 1
            elif 12 <= hour < 18:
                time_slots['afternoon'] = time_slots.get('afternoon', 0) + 1
            elif 18 <= hour < 22:
                time_slots['evening'] = time_slots.get('evening', 0) + 1
            else:
                time_slots['night'] = time_slots.get('night', 0) + 1
        
        return time_slots
    
    def _get_preferred_units(self, bookings):
        """Get customer's preferred units"""
        unit_preferences = {}
        for booking in bookings:
            unit_name = booking.slot.unit.name if booking.slot.unit else 'General'
            unit_preferences[unit_name] = unit_preferences.get(unit_name, 0) + 1
        
        return unit_preferences
    
    def generate_comprehensive_report(self, turf_id, start_date, end_date, report_type='custom'):
        """Generate comprehensive analytics report"""
        turf = Turf.objects.get(id=turf_id)
        
        # Calculate all analytics for the date range
        report_data = {
            'turf_info': {
                'name': turf.name,
                'location': turf.location,
                'city': turf.city,
            },
            'date_range': {
                'start': start_date,
                'end': end_date,
            },
            'summary': {},
            'daily_analytics': [],
            'unit_analytics': {},
            'customer_analytics': {},
            'revenue_analytics': {},
            'performance_metrics': {},
            'charts_data': {},
        }
        
        # Generate daily analytics for the period
        current_date = start_date
        while current_date <= end_date:
            daily_analytics = self.calculate_daily_analytics(current_date)
            if turf_id in daily_analytics:
                report_data['daily_analytics'].append(daily_analytics[turf_id])
            current_date += timedelta(days=1)
        
        # Generate unit analytics
        unit_analytics = self.calculate_unit_analytics()
        report_data['unit_analytics'] = unit_analytics
        
        # Generate customer analytics
        customer_analytics = self.calculate_customer_analytics()
        report_data['customer_analytics'] = customer_analytics
        
        # Generate revenue analytics
        revenue_analytics = self.calculate_revenue_analytics()
        report_data['revenue_analytics'] = revenue_analytics
        
        # Generate performance metrics
        performance_metrics = self.generate_performance_metrics('monthly')
        report_data['performance_metrics'] = performance_metrics
        
        # Calculate summary
        total_revenue = sum(day.total_revenue for day in report_data['daily_analytics'])
        total_bookings = sum(day.total_bookings for day in report_data['daily_analytics'])
        total_customers = sum(day.unique_customers for day in report_data['daily_analytics'])
        avg_utilization = sum(day.utilization_rate for day in report_data['daily_analytics']) / len(report_data['daily_analytics']) if report_data['daily_analytics'] else 0
        
        report_data['summary'] = {
            'total_revenue': total_revenue,
            'total_bookings': total_bookings,
            'total_customers': total_customers,
            'average_utilization': avg_utilization,
            'average_booking_value': total_revenue / total_bookings if total_bookings > 0 else 0,
        }
        
        # Generate charts data
        report_data['charts_data'] = self._generate_charts_data(report_data)
        
        # Save report
        report = AnalyticsReport.objects.create(
            turf=turf,
            report_type=report_type,
            report_name=f"{report_type.title()} Report - {turf.name}",
            date_range_start=start_date,
            date_range_end=end_date,
            report_data=report_data,
            charts_data=report_data['charts_data'],
            summary=f"Total Revenue: ₹{total_revenue:,.2f}, Total Bookings: {total_bookings}, Average Utilization: {avg_utilization:.1f}%",
            generated_by=self.owner,
        )
        
        return report
    
    def _generate_charts_data(self, report_data):
        """Generate data for charts"""
        charts_data = {
            'revenue_trend': {
                'labels': [],
                'data': [],
            },
            'booking_trend': {
                'labels': [],
                'data': [],
            },
            'utilization_trend': {
                'labels': [],
                'data': [],
            },
            'unit_performance': {
                'labels': [],
                'data': [],
            },
            'payment_methods': {
                'labels': ['Online', 'Venue', 'Advance'],
                'data': [0, 0, 0],
            },
            'customer_segments': {
                'labels': ['New', 'Repeat', 'VIP'],
                'data': [0, 0, 0],
            },
        }
        
        # Process daily analytics for trends
        for daily in report_data['daily_analytics']:
            charts_data['revenue_trend']['labels'].append(daily.date.strftime('%Y-%m-%d'))
            charts_data['revenue_trend']['data'].append(float(daily.total_revenue))
            
            charts_data['booking_trend']['labels'].append(daily.date.strftime('%Y-%m-%d'))
            charts_data['booking_trend']['data'].append(daily.total_bookings)
            
            charts_data['utilization_trend']['labels'].append(daily.date.strftime('%Y-%m-%d'))
            charts_data['utilization_trend']['data'].append(float(daily.utilization_rate))
        
        # Process unit analytics
        for unit_id, unit_analytics in report_data['unit_analytics'].items():
            unit = TurfUnit.objects.get(id=unit_id)
            charts_data['unit_performance']['labels'].append(unit.name)
            charts_data['unit_performance']['data'].append(float(unit_analytics.total_revenue))
        
        # Process payment methods
        total_online = sum(day.online_payments for day in report_data['daily_analytics'])
        total_venue = sum(day.venue_payments for day in report_data['daily_analytics'])
        total_advance = sum(day.advance_payments for day in report_data['daily_analytics'])
        
        charts_data['payment_methods']['data'] = [
            float(total_online),
            float(total_venue),
            float(total_advance),
        ]
        
        # Process customer segments
        total_new = sum(day.new_customers for day in report_data['daily_analytics'])
        total_repeat = sum(day.repeat_customers for day in report_data['daily_analytics'])
        total_vip = len([c for c in report_data['customer_analytics'].values() if c.customer_status == 'vip'])
        
        charts_data['customer_segments']['data'] = [total_new, total_repeat, total_vip]
        
        return charts_data
