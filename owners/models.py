from django.db import models
from django.conf import settings


class Owner(models.Model):
    """
    Owner model - Separate table for owner-specific data.
    Links to User but maintains separate data structure to avoid collisions.
    Only users with role='owner' or role='admin' can have owner profiles.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owner_profile',
        db_index=True,
        limit_choices_to={'role__in': ['owner', 'admin']}
    )
    
    # Owner-specific business information
    business_name = models.CharField(max_length=200, db_index=True)
    business_registration_number = models.CharField(max_length=100, blank=True)
    business_address = models.TextField()
    business_city = models.CharField(max_length=100)
    business_state = models.CharField(max_length=100)
    business_zip_code = models.CharField(max_length=20)
    business_country = models.CharField(max_length=100, default='India')
    
    # Contact information
    business_phone = models.CharField(max_length=15)
    business_email = models.EmailField()
    alternate_phone = models.CharField(max_length=15, blank=True)
    
    # Business details
    business_type = models.CharField(max_length=100, blank=True)
    tax_id = models.CharField(max_length=50, blank=True)
    gst_number = models.CharField(max_length=50, blank=True)
    
    # Verification status
    is_verified = models.BooleanField(default=False, db_index=True)
    verification_documents = models.FileField(
        upload_to='owners/documents/',
        blank=True,
        null=True
    )
    verified_at = models.DateTimeField(blank=True, null=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_owners',
        limit_choices_to={'role': 'admin'}
    )
    
    # Status
    is_active = models.BooleanField(default=True, db_index=True)
    is_suspended = models.BooleanField(default=False)
    suspension_reason = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    upgraded_at = models.DateTimeField(auto_now_add=True)  # When user upgraded to owner
    
    class Meta:
        db_table = 'owners_owner'
        verbose_name = 'Owner'
        verbose_name_plural = 'Owners'
        # Optimized indexes for fast queries
        indexes = [
            models.Index(fields=['is_active', 'is_verified'], name='owner_active_verified_idx'),
            models.Index(fields=['business_name'], name='owner_business_name_idx'),
            models.Index(fields=['user', 'is_active'], name='owner_user_active_idx'),
            models.Index(fields=['created_at'], name='owner_created_idx'),
        ]
    
    def __str__(self):
        return f"{self.business_name} - {self.user.username}"


class OwnerBankDetails(models.Model):
    """
    Separate table for owner banking information.
    Keeps financial data isolated from user data to prevent collisions.
    """
    owner = models.OneToOneField(
        Owner,
        on_delete=models.CASCADE,
        related_name='bank_details',
        db_index=True
    )
    
    account_holder_name = models.CharField(max_length=200)
    account_number = models.CharField(max_length=50)
    ifsc_code = models.CharField(max_length=20)
    bank_name = models.CharField(max_length=200)
    branch_name = models.CharField(max_length=200, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'owners_ownerbankdetails'
        verbose_name = 'Owner Bank Details'
        verbose_name_plural = 'Owner Bank Details'
        indexes = [
            models.Index(fields=['owner'], name='bankdetails_owner_idx'),
        ]
    
    def __str__(self):
        return f"Bank details for {self.owner.business_name}"


class OwnerRequest(models.Model):
    """
    Model to store owner registration requests from the owner-forms page.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    # Business Details
    full_name = models.CharField(max_length=200)
    turf_name = models.CharField(max_length=200)
    owner_contact_number = models.CharField(max_length=15)
    email_id = models.EmailField()
    
    # Location Details
    area = models.CharField(max_length=200)
    city = models.CharField(max_length=200)
    google_map_link = models.URLField(blank=True, null=True)
    pincode = models.CharField(max_length=10)
    country = models.CharField(max_length=100, default='India')
    
    # Additional Information
    business_description = models.TextField(blank=True)
    
    # Status and Admin Actions
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_owner_requests',
        limit_choices_to={'role': 'admin'}
    )
    reviewed_at = models.DateTimeField(blank=True, null=True)
    rejection_reason = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'owners_ownerrequest'
        verbose_name = 'Owner Request'
        verbose_name_plural = 'Owner Requests'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status'], name='ownerrequest_status_idx'),
            models.Index(fields=['created_at'], name='ownerrequest_created_idx'),
            models.Index(fields=['email_id'], name='ownerrequest_email_idx'),
        ]
    
    def __str__(self):
        return f"{self.turf_name} - {self.full_name} ({self.status})"