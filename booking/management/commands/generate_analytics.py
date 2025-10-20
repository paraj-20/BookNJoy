# booking/management/commands/generate_analytics.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date, timedelta
from booking.analytics_service import AdvancedAnalyticsService
from booking.models import Turf

class Command(BaseCommand):
    help = 'Generate analytics data for all turfs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=30,
            help='Number of days to generate analytics for (default: 30)'
        )
        parser.add_argument(
            '--turf-id',
            type=int,
            help='Generate analytics for specific turf ID only'
        )

    def handle(self, *args, **options):
        days = options['days']
        turf_id = options.get('turf_id')
        
        self.stdout.write(f'Generating analytics for last {days} days...')
        
        if turf_id:
            turfs = Turf.objects.filter(id=turf_id)
        else:
            turfs = Turf.objects.all()
        
        analytics_service = AdvancedAnalyticsService()
        
        for turf in turfs:
            self.stdout.write(f'Processing turf: {turf.name}')
            
            # Generate analytics for each day
            for i in range(days):
                target_date = timezone.now().date() - timedelta(days=i)
                
                try:
                    # Generate daily analytics
                    analytics_service.calculate_daily_analytics(target_date)
                    analytics_service.calculate_unit_analytics(target_date)
                    analytics_service.calculate_revenue_analytics(target_date)
                    
                    self.stdout.write(f'  ✓ {target_date}')
                except Exception as e:
                    self.stdout.write(f'  ✗ {target_date} - Error: {str(e)}')
            
            # Generate customer analytics
            try:
                analytics_service.calculate_customer_analytics()
                self.stdout.write(f'  ✓ Customer analytics generated')
            except Exception as e:
                self.stdout.write(f'  ✗ Customer analytics failed: {str(e)}')
            
            # Generate performance metrics
            try:
                analytics_service.generate_performance_metrics('monthly')
                self.stdout.write(f'  ✓ Performance metrics generated')
            except Exception as e:
                self.stdout.write(f'  ✗ Performance metrics failed: {str(e)}')
        
        self.stdout.write(
            self.style.SUCCESS('Analytics generation completed successfully!')
        )
