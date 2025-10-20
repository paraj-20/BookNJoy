# Enhanced Admin URLs for TurfBook Pro
from django.urls import path
from . import admin_views_enhanced

urlpatterns = [
    # Enhanced Dashboard
    path('dashboard/enhanced/', admin_views_enhanced.admin_dashboard_enhanced, name='admin_dashboard_enhanced'),
    
    # Analytics
    path('analytics/turf/<int:turf_id>/', admin_views_enhanced.admin_turf_analytics, name='admin_turf_analytics'),
    
    # Enhanced CRUD Operations
    path('crud/turfs/', admin_views_enhanced.admin_crud_turf, name='admin_crud_turf'),
    path('crud/bookings/', admin_views_enhanced.admin_crud_booking, name='admin_crud_booking'),
    path('crud/users/', admin_views_enhanced.admin_crud_user, name='admin_crud_user'),
    path('crud/users/<int:user_id>/edit/', admin_views_enhanced.admin_edit_user, name='admin_edit_user'),
    path('crud/users/<int:user_id>/delete/', admin_views_enhanced.admin_delete_user, name='admin_delete_user'),
    
    # Bulk Operations
    path('bulk-operations/', admin_views_enhanced.admin_bulk_operations, name='admin_bulk_operations'),
    
    # Data Export
    path('export/', admin_views_enhanced.admin_export_data, name='admin_export_data'),
    
    # System Settings
    path('settings/', admin_views_enhanced.admin_system_settings, name='admin_system_settings'),
    
    # Slots Management
    path('slots-management/', admin_views_enhanced.admin_slots_management, name='admin_slots_management'),
    path('slots-by-date/', admin_views_enhanced.admin_slots_by_date, name='admin_slots_by_date'),
    path('slot-edit/', admin_views_enhanced.admin_slot_edit, name='admin_slot_edit'),
    path('slot-delete/', admin_views_enhanced.admin_slot_delete, name='admin_slot_delete'),
    path('bulk-slot-operations/', admin_views_enhanced.admin_bulk_slot_operations, name='admin_bulk_slot_operations'),
]
