from django.db import models
from django.conf import settings


class AdminProfile(models.Model):
    """
    Admin model - Separate table for admin-specific data.
    Links to User but maintains separate data structure.
    Only users with role='admin' can have admin profiles.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='admin_profile',
        db_index=True,
        limit_choices_to={'role': 'admin'}
    )
    
    # Admin-specific information
    employee_id = models.CharField(max_length=50, unique=True, db_index=True)
    department = models.CharField(max_length=100, blank=True)
    designation = models.CharField(max_length=100, blank=True)
    
    # Permissions (can be extended for granular control)
    can_manage_users = models.BooleanField(default=True)
    can_manage_owners = models.BooleanField(default=True)
    can_manage_bookings = models.BooleanField(default=True)
    can_manage_payments = models.BooleanField(default=True)
    can_manage_settings = models.BooleanField(default=False)  # Only super admins
    
    # Activity tracking
    last_login_ip = models.GenericIPAddressField(blank=True, null=True)
    last_activity = models.DateTimeField(auto_now=True)
    
    # Status
    is_active = models.BooleanField(default=True, db_index=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'admins_adminprofile'
        verbose_name = 'Admin Profile'
        verbose_name_plural = 'Admin Profiles'
        # Optimized indexes for fast queries
        indexes = [
            models.Index(fields=['is_active', 'employee_id'], name='admin_active_employee_idx'),
            models.Index(fields=['user', 'is_active'], name='admin_user_active_idx'),
            models.Index(fields=['created_at'], name='admin_created_idx'),
        ]
    
    def __str__(self):
        return f"Admin: {self.user.username} ({self.employee_id})"


class AdminActivityLog(models.Model):
    """
    Separate table for admin activity logs.
    Tracks all admin actions for audit purposes.
    Keeps activity data separate to prevent collisions.
    """
    ACTION_TYPES = [
        ('user_created', 'User Created'),
        ('user_updated', 'User Updated'),
        ('user_deleted', 'User Deleted'),
        ('owner_verified', 'Owner Verified'),
        ('owner_suspended', 'Owner Suspended'),
        ('booking_modified', 'Booking Modified'),
        ('payment_processed', 'Payment Processed'),
        ('settings_changed', 'Settings Changed'),
    ]
    
    admin = models.ForeignKey(
        AdminProfile,
        on_delete=models.SET_NULL,
        null=True,
        related_name='activity_logs',
        db_index=True
    )
    
    action_type = models.CharField(max_length=50, choices=ACTION_TYPES, db_index=True)
    description = models.TextField()
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='admin_actions'
    )
    
    # Additional data as JSON (for flexibility)
    metadata = models.JSONField(default=dict, blank=True)
    
    # IP and user agent for security
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.CharField(max_length=500, blank=True)
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        db_table = 'admins_adminactivitylog'
        verbose_name = 'Admin Activity Log'
        verbose_name_plural = 'Admin Activity Logs'
        # Optimized indexes for fast queries
        indexes = [
            models.Index(fields=['admin', 'created_at'], name='activitylog_admin_created_idx'),
            models.Index(fields=['action_type', 'created_at'], name='activitylog_action_created_idx'),
            models.Index(fields=['created_at'], name='activitylog_created_idx'),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.action_type} by {self.admin.user.username if self.admin else 'System'} at {self.created_at}"
