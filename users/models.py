from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator


class User(AbstractUser):
    """
    Base User model - Everyone signs up as a User first.
    Users can later upgrade to Owner role.
    All authentication happens through this model.
    """
    ROLE_CHOICES = [
        ('user', 'User'),
        ('owner', 'Owner'),
        ('admin', 'Admin'),
    ]
    
    # Role field - defaults to 'user' for all new signups
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default='user',
        db_index=True  # Indexed for fast role-based queries
    )
    
    # Additional user fields
    full_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(
        max_length=15,
        blank=True,
        validators=[RegexValidator(
            regex=r'^\+?1?\d{9,15}$',
            message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
        )]
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Flags
    is_verified = models.BooleanField(default=False)
    is_active_owner = models.BooleanField(default=False)  # True when upgraded to owner
    
    class Meta:
        db_table = 'users_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        # Optimized indexes for fast queries
        indexes = [
            models.Index(fields=['role', 'is_active'], name='user_role_active_idx'),
            models.Index(fields=['email'], name='user_email_idx'),
            models.Index(fields=['username'], name='user_username_idx'),
            models.Index(fields=['created_at'], name='user_created_idx'),
        ]
    
    def __str__(self):
        return f"{self.username} ({self.role})"
    
    def is_owner(self):
        """Check if user has owner role"""
        return self.role == 'owner' or self.is_active_owner
    
    def is_admin_user(self):
        """Check if user has admin role"""
        return self.role == 'admin' or self.is_superuser


class UserProfile(models.Model):
    """
    Extended profile information for Users.
    Separate table to avoid data collision with Owner/Admin data.
    This keeps user-specific data isolated.
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='user_profile',
        db_index=True
    )
    
    # User-specific fields
    avatar = models.ImageField(upload_to='users/avatars/', blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True)
    date_of_birth = models.DateField(blank=True, null=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    zip_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, blank=True)
    
    # Preferences
    preferred_language = models.CharField(max_length=10, default='en')
    email_notifications = models.BooleanField(default=True)
    sms_notifications = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_userprofile'
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
        indexes = [
            models.Index(fields=['user'], name='userprofile_user_idx'),
        ]
    
    def __str__(self):
        return f"Profile of {self.user.username}"
