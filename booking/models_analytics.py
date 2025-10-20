# booking/models_analytics.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
from datetime import datetime, timedelta
import json

class BusinessAnalytics(models.Model):
    """Comprehensive business analytics for owners"""
    turf = models.ForeignKey('booking.Turf', on_delete=models.CASCADE, related_name='business_analytics')
    date = models.DateField()
    
    # Revenue Metrics
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    online_payments = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    venue_payments = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    advance_payments = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Booking Metrics
    total_bookings = models.PositiveIntegerField(default=0)
    confirmed_bookings = models.PositiveIntegerField(default=0)
    cancelled_bookings = models.PositiveIntegerField(default=0)
    no_show_bookings = models.PositiveIntegerField(default=0)
    
    # Operational Metrics
    total_slots_available = models.PositiveIntegerField(default=0)
    slots_booked = models.PositiveIntegerField(default=0)
    utilization_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Customer Metrics
    unique_customers = models.PositiveIntegerField(default=0)
    repeat_customers = models.PositiveIntegerField(default=0)
    new_customers = models.PositiveIntegerField(default=0)
    
    # Profit Analysis
    gross_profit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_profit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    profit_margin = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Additional Metrics
    average_booking_value = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    peak_hours_data = models.JSONField(default=dict)
    popular_units = models.JSONField(default=dict)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['turf', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['turf', 'date']),
            models.Index(fields=['date']),
        ]
    
    def __str__(self):
        return f"{self.turf.name} - {self.date} Analytics"
    
    @property
    def profit_percentage(self):
        """Calculate profit percentage"""
        if self.total_revenue > 0:
            return (self.net_profit / self.total_revenue) * 100
        return 0
    
    @property
    def revenue_breakdown(self):
        """Get revenue breakdown"""
        return {
            'online_payments': float(self.online_payments),
            'venue_payments': float(self.venue_payments),
            'advance_payments': float(self.advance_payments),
            'total': float(self.total_revenue)
        }

class UnitAnalytics(models.Model):
    """Unit-wise analytics for detailed insights"""
    unit = models.ForeignKey('booking.TurfUnit', on_delete=models.CASCADE, related_name='unit_analytics')
    date = models.DateField()
    
    # Unit Performance
    total_bookings = models.PositiveIntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    utilization_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Time-based Analytics
    morning_bookings = models.PositiveIntegerField(default=0)
    afternoon_bookings = models.PositiveIntegerField(default=0)
    evening_bookings = models.PositiveIntegerField(default=0)
    night_bookings = models.PositiveIntegerField(default=0)
    
    # Revenue by Time
    morning_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    afternoon_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    evening_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    night_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Customer Analytics
    unique_customers = models.PositiveIntegerField(default=0)
    repeat_customers = models.PositiveIntegerField(default=0)
    
    # Performance Metrics
    average_booking_duration = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    peak_hour = models.CharField(max_length=20, blank=True)
    revenue_per_hour = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['unit', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.unit.name} - {self.date} Analytics"

class CustomerAnalytics(models.Model):
    """Customer behavior and loyalty analytics"""
    turf = models.ForeignKey('booking.Turf', on_delete=models.CASCADE, related_name='customer_analytics')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='customer_analytics')
    
    # Customer Metrics
    total_bookings = models.PositiveIntegerField(default=0)
    total_spent = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    first_booking_date = models.DateTimeField()
    last_booking_date = models.DateTimeField()
    
    # Loyalty Metrics
    loyalty_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    customer_lifetime_value = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    average_booking_value = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    
    # Behavior Patterns
    preferred_time_slots = models.JSONField(default=list)
    preferred_units = models.JSONField(default=list)
    booking_frequency_days = models.PositiveIntegerField(default=0)
    
    # Status
    customer_status = models.CharField(max_length=20, default='active')  # active, inactive, vip
    is_repeat_customer = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['turf', 'customer']
        ordering = ['-total_spent']
    
    def __str__(self):
        return f"{self.customer.username} - {self.turf.name} Analytics"

class RevenueAnalytics(models.Model):
    """Detailed revenue tracking and profit analysis"""
    turf = models.ForeignKey('booking.Turf', on_delete=models.CASCADE, related_name='revenue_analytics')
    date = models.DateField()
    
    # Revenue Streams
    booking_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    advance_payment_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    venue_payment_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Payment Methods
    online_payments = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cash_payments = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    wallet_payments = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Cost Analysis
    platform_fees = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_gateway_fees = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    operational_costs = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Profit Calculations
    gross_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_costs = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_profit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    profit_margin = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Additional Metrics
    average_transaction_value = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    refunds = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discounts_given = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['turf', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.turf.name} - {self.date} Revenue Analytics"
    
    @property
    def profit_breakdown(self):
        """Detailed profit breakdown"""
        return {
            'gross_revenue': float(self.gross_revenue),
            'platform_fees': float(self.platform_fees),
            'payment_fees': float(self.payment_gateway_fees),
            'operational_costs': float(self.operational_costs),
            'total_costs': float(self.total_costs),
            'net_profit': float(self.net_profit),
            'profit_margin': float(self.profit_margin)
        }

class PerformanceMetrics(models.Model):
    """Key Performance Indicators and metrics"""
    turf = models.ForeignKey('booking.Turf', on_delete=models.CASCADE, related_name='performance_metrics')
    period_type = models.CharField(max_length=20)  # daily, weekly, monthly, yearly
    period_start = models.DateField()
    period_end = models.DateField()
    
    # KPIs
    revenue_growth = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    booking_growth = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    customer_growth = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    utilization_growth = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    
    # Efficiency Metrics
    revenue_per_slot = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    revenue_per_customer = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    customer_retention_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Comparison Metrics
    previous_period_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    previous_period_bookings = models.PositiveIntegerField(default=0)
    previous_period_customers = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['turf', 'period_type', 'period_start']
        ordering = ['-period_start']
    
    def __str__(self):
        return f"{self.turf.name} - {self.period_type} Metrics"

class AnalyticsReport(models.Model):
    """Generated analytics reports"""
    turf = models.ForeignKey('booking.Turf', on_delete=models.CASCADE, related_name='analytics_reports')
    report_type = models.CharField(max_length=50)  # daily, weekly, monthly, custom
    report_name = models.CharField(max_length=200)
    date_range_start = models.DateField()
    date_range_end = models.DateField()
    
    # Report Data
    report_data = models.JSONField()
    charts_data = models.JSONField(default=dict)
    summary = models.TextField(blank=True)
    
    # Report Status
    status = models.CharField(max_length=20, default='generated')  # generating, generated, failed
    generated_by = models.ForeignKey(User, on_delete=models.CASCADE)
    generated_at = models.DateTimeField(auto_now_add=True)
    
    # Export Options
    pdf_path = models.CharField(max_length=500, blank=True)
    excel_path = models.CharField(max_length=500, blank=True)
    
    class Meta:
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"{self.report_name} - {self.turf.name}"
