# Enhanced Owner URLs for TurfBook Pro
from django.urls import path
from . import owner_views_enhanced

urlpatterns = [
    # Enhanced Owner Dashboard
    path('dashboard/enhanced/', owner_views_enhanced.owner_dashboard_enhanced, name='owner_dashboard_enhanced'),
    
    # Turf Management
    path('turfs/', owner_views_enhanced.owner_turf_management, name='owner_turf_management'),
    path('turfs/create/', owner_views_enhanced.owner_turf_create, name='owner_turf_create'),
    path('turfs/<int:turf_id>/edit/', owner_views_enhanced.owner_turf_edit, name='owner_turf_edit'),
    path('turfs/<int:turf_id>/delete/', owner_views_enhanced.owner_turf_delete, name='owner_turf_delete'),
    path('turfs/<int:turf_id>/analytics/', owner_views_enhanced.owner_turf_analytics, name='owner_turf_analytics'),
    
    # Unit Management
    path('units/', owner_views_enhanced.owner_unit_management, name='owner_unit_management'),
    path('units/create/', owner_views_enhanced.owner_unit_create, name='owner_unit_create'),
    path('units/<int:unit_id>/edit/', owner_views_enhanced.owner_unit_edit, name='owner_unit_edit'),
    path('units/<int:unit_id>/delete/', owner_views_enhanced.owner_unit_delete, name='owner_unit_delete'),
    
    # Booking Management
    path('bookings/', owner_views_enhanced.owner_booking_management, name='owner_booking_management'),
    
    # Pricing Management
    path('pricing/', owner_views_enhanced.owner_pricing_management, name='owner_pricing_management'),
    
    # Slots Management
    path('slots/', owner_views_enhanced.owner_slots_management, name='owner_slots_management'),
    path('slots/bulk/', owner_views_enhanced.owner_bulk_slots, name='owner_bulk_slots'),
    path('slots/<int:slot_id>/edit/', owner_views_enhanced.owner_slot_edit, name='owner_slot_edit'),
    path('slots/<int:slot_id>/delete/', owner_views_enhanced.owner_slot_delete, name='owner_slot_delete'),
    path('slots/by-date/', owner_views_enhanced.owner_slots_by_date, name='owner_slots_by_date'),
    path('slots/bulk-operations/', owner_views_enhanced.owner_bulk_slot_operations, name='owner_bulk_slot_operations'),
    
    # Analytics
    path('analytics/', owner_views_enhanced.owner_analytics, name='owner_analytics'),
    path('advanced-analytics/', owner_views_enhanced.advanced_analytics_dashboard, name='owner_advanced_analytics'),
    
    # Data Export
    path('export/', owner_views_enhanced.owner_export_data, name='owner_export_data'),
]
