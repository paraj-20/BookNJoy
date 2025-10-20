# booking/urls_analytics.py
from django.urls import path
from . import views_analytics

app_name = 'analytics'

urlpatterns = [
    # Advanced Analytics Dashboard
    path('owner/advanced-analytics/', views_analytics.advanced_analytics_dashboard, name='advanced_analytics_dashboard'),
    path('analytics/admin/advanced-analytics/', views_analytics.admin_advanced_analytics_dashboard, name='admin_advanced_analytics'),
    
    # Analytics API endpoints
    path('api/analytics/', views_analytics.analytics_api, name='analytics_api'),
    
    # Unit Analytics
    path('owner/unit-analytics/<int:unit_id>/', views_analytics.unit_analytics_detail, name='unit_analytics_detail'),
    
    # Customer Analytics
    path('owner/customer-analytics/', views_analytics.customer_analytics, name='customer_analytics'),
    
    # Revenue Analytics
    path('owner/revenue-analytics/', views_analytics.revenue_analytics, name='revenue_analytics'),
    
    # Report Generation
    path('owner/generate-report/', views_analytics.generate_analytics_report, name='generate_analytics_report'),
    path('owner/view-report/<int:report_id>/', views_analytics.view_analytics_report, name='view_analytics_report'),
    
    # Data Export
    path('owner/export-analytics/', views_analytics.export_analytics_data, name='export_analytics_data'),
]
