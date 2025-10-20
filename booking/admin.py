from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django import forms
from django.contrib.admin import widgets
from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from datetime import date, timedelta, time, datetime
from typing import Any, Dict, List, Optional, Union

from .models import (
    Turf, 
    Slot, 
    Booking, 
    Profile, 
    OtpToken, 
    MediaAsset, 
    OwnerSignupRequest,
    PasswordResetToken,
    LoginOtpToken,
    SportCategory,
    Payment,
    Advertisement,
    TurfUnit,
    Session,
    DayType,
    CustomerSupport,
    PricingMatrix,
    ContactQuery,
    AdvancePaymentPercentage,
    OfflineBooking,
    TwilioWhatsAppSettings,
    TurfReview,
    ReviewHelpfulVote,
)

# Twilio WhatsApp admin is now included directly in this file

# Enhanced bulk slot creation form with better styling
class BulkSlotCreationForm(forms.Form):
    turf = forms.ModelChoiceField(
        queryset=Turf.objects.all(),  # type: ignore
        required=True,
        help_text="Select the turf first",
        widget=forms.Select(attrs={
            'class': 'form-control',
            'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
        })
    )
    
    unit = forms.ModelChoiceField(
        queryset=TurfUnit.objects.none(),  # type: ignore
        required=True,
        help_text="Select the unit for this turf",
        widget=forms.Select(attrs={
            'class': 'form-control',
            'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
        })
    )
    
    start_date = forms.DateField(
        required=True,
        help_text="Start date for bulk slot creation",
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
        })
    )
    
    end_date = forms.DateField(
        required=True,
        help_text="End date for bulk slot creation",
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
        })
    )
    
    start_time = forms.TimeField(
        required=True,
        help_text="Start time for slots (e.g., 06:00)",
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time',
            'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
        })
    )
    
    end_time = forms.TimeField(
        required=True,
        help_text="End time for slots (e.g., 22:00)",
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time',
            'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
        })
    )
    
    slot_duration = forms.ChoiceField(
        choices=[(1, '1 Hour'), (2, '2 Hours'), (3, '3 Hours'), (4, '4 Hours')],
        initial=2,
        required=True,
        help_text="Duration for each slot",
        widget=forms.Select(attrs={
            'class': 'form-control',
            'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
        })
    )
    
    price = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        required=False,
        help_text="Price per hour (leave empty for auto-pricing)",
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'min': '0',
            'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # If we have a turf, populate units
        if 'turf' in self.initial:
            turf_id = self.initial['turf']
            if turf_id:
                self.fields['unit'].queryset = TurfUnit.objects.filter(turf_id=turf_id, is_active=True)  # type: ignore
        elif self.data and self.data.get('turf'):
            try:
                turf_value = self.data.get('turf')
                # Handle both single values and lists
                if isinstance(turf_value, list):
                    turf_id = int(turf_value[0]) if turf_value else None
                else:
                    turf_id = int(turf_value) if turf_value else None
                
                if turf_id:
                    self.fields['unit'].queryset = TurfUnit.objects.filter(turf_id=turf_id, is_active=True)  # type: ignore
            except (ValueError, TypeError):
                pass
        
        # Set initial queryset for unit field
        if not self.data or not self.data.get('turf'):
            self.fields['unit'].queryset = TurfUnit.objects.none()  # type: ignore
    
    def clean(self):
        cleaned_data = super().clean()
        
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        slot_duration = cleaned_data.get('slot_duration')
        
        if start_date and end_date:
            if start_date >= end_date:
                raise forms.ValidationError("End date must be after start date")
            
            if start_date < date.today():
                raise forms.ValidationError("Cannot create slots for past dates")
            
            # Check if date range is too large (prevent accidental bulk creation)
            days_diff = (end_date - start_date).days
            if days_diff > 30:
                raise forms.ValidationError("Date range cannot exceed 30 days for bulk creation")
        
        if start_time and end_time:
            if start_time >= end_time:
                raise forms.ValidationError("End time must be after start time")
            
            # Check if time range is reasonable
            time_diff = datetime.combine(date.today(), end_time) - datetime.combine(date.today(), start_time)
            if time_diff.total_seconds() < 3600:  # Less than 1 hour
                raise forms.ValidationError("Time range must be at least 1 hour")
        
        if slot_duration and start_time and end_time:
            # Check if slot duration fits in the time range
            time_diff = datetime.combine(date.today(), end_time) - datetime.combine(date.today(), start_time)
            max_slots = int(time_diff.total_seconds() / 3600) // int(slot_duration)
            if max_slots == 0:
                raise forms.ValidationError(f"Slot duration ({slot_duration} hours) is too long for the selected time range")
        
        return cleaned_data

# Enhanced Slot Admin with improved form layouts
@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    """Admin for slots with bulk creation capability and enhanced UI"""
    change_list_template = 'admin/booking/bulk_slot_creation.html'
    
    list_display = ['turf', 'unit', 'date', 'start_time', 'end_time', 'session', 'day_type', 'price_display', 'status_display']
    list_filter = ['turf', 'unit', 'date', 'session', 'day_type', 'is_booked']
    search_fields = ['turf__name', 'unit__name', 'date']
    ordering = ['-date', 'start_time']
    readonly_fields = ['is_booked', 'is_held', 'held_until']
    autocomplete_fields = ['turf', 'unit']
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('turf', 'unit', 'date', 'start_time', 'end_time'),
            'classes': ('wide',)
        }),
        ('Session & Day Type', {
            'fields': ('session', 'day_type'),
            'classes': ('wide',)
        }),
        ('Pricing', {
            'fields': ('price',),
            'classes': ('wide',)
        }),
        ('Status', {
            'fields': ('is_booked', 'is_held', 'held_until'),
            'classes': ('collapse',)
        }),
    )
    
    formfield_overrides = {
        models.DateField: {'widget': widgets.AdminDateWidget},
        models.TimeField: {'widget': widgets.AdminTimeWidget},
        models.DecimalField: {'widget': widgets.AdminTextInputWidget},
    }
    
    def price_display(self, obj):
        if obj.price:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{}</span>', f"{obj.price:.2f}")
        return format_html('<span style="color: gray;">Not set</span>')
    price_display.short_description = 'Price'
    price_display.admin_order_field = 'price'
    
    def status_display(self, obj):
        if obj.is_booked:
            return format_html('<span style="color: red; font-weight: bold;">Booked</span>')
        elif obj.is_held:
            return format_html('<span style="color: orange; font-weight: bold;">Held</span>')
        else:
            return format_html('<span style="color: green; font-weight: bold;">Available</span>')
    status_display.short_description = 'Status'
    
    def save_model(self, request, obj, form, change):
        """Auto-detect session and day type if not set"""
        if not obj.session:
            obj.session = self.detect_session(obj.start_time)
        if not obj.day_type:
            obj.day_type = self.detect_day_type(obj.date)
        super().save_model(request, obj, form, change)
    
    def changelist_view(self, request, extra_context=None):
        """Custom changelist view for bulk slot creation"""
        if request.method == 'POST':
            form = BulkSlotCreationForm(request.POST)
            if form.is_valid():
                try:
                    result = self.create_bulk_slots(form.cleaned_data)
                    
                    # Create detailed success message
                    message_parts = []
                    if result['created'] > 0:
                        message_parts.append(f"Created {result['created']} slots")
                    if result['skipped'] > 0:
                        message_parts.append(f"Skipped {result['skipped']} existing slots")
                    if result['errors'] > 0:
                        message_parts.append(f"Failed to create {result['errors']} slots")
                    
                    if result['created'] > 0:
                        messages.success(request, ' | '.join(message_parts))
                    elif result['skipped'] > 0:
                        messages.warning(request, ' | '.join(message_parts))
                    else:
                        messages.error(request, 'No slots were created. ' + ' | '.join(message_parts))
                    
                    return redirect('admin:booking_slot_changelist')
                except Exception as e:
                    messages.error(request, f'Error creating slots: {str(e)}')
        else:
            form = BulkSlotCreationForm()
        
        context = {
            'form': form,
            'title': 'Create Bulk Slots',
            'opts': self.model._meta,
            'has_add_permission': True,
            'has_change_permission': True,
            'has_delete_permission': True,
        }
        return render(request, self.change_list_template, context)
    
    def create_bulk_slots(self, cleaned_data):
        """Create multiple slots based on form data with proper validation and error handling"""
        
        turf = cleaned_data['turf']
        unit = cleaned_data['unit']
        start_date = cleaned_data['start_date']
        end_date = cleaned_data['end_date']
        start_time = cleaned_data['start_time']
        end_time = cleaned_data['end_time']
        slot_duration = int(cleaned_data['slot_duration'])
        price = cleaned_data.get('price')
        
        # Ensure Session and DayType objects exist
        self._ensure_session_daytype_objects()
        
        created_count = 0
        skipped_count = 0
        error_count = 0
        current_date = start_date
        
        try:
            with transaction.atomic():  # type: ignore
                while current_date <= end_date:
                    # Create slots for this day
                    current_time = start_time
                    
                    while current_time < end_time:
                        # Calculate end time for this slot properly
                        slot_end_time = self._calculate_slot_end_time(current_time, slot_duration)
                        
                        # Check if this slot would go beyond the end time
                        if slot_end_time > end_time:
                            break
                        
                        # Check if slot already exists
                        if self._slot_exists(turf, unit, current_date, current_time):
                            skipped_count += 1
                            current_time = slot_end_time
                            continue
                        
                        # Auto-detect session and day type for each slot
                        slot_session = self.detect_session(current_time)
                        slot_day_type = self.detect_day_type(current_date)
                        
                        # Calculate price if not provided
                        slot_price = price or self._calculate_slot_price(unit, slot_session, slot_day_type)
                        
                        # Create the slot
                        try:
                            Slot.objects.create(  # type: ignore
                                turf=turf,
                                unit=unit,
                                date=current_date,
                                start_time=current_time,
                                end_time=slot_end_time,
                                session=slot_session,
                                day_type=slot_day_type,
                                price=slot_price
                            )
                            created_count += 1
                        except Exception as e:
                            error_count += 1
                            # Log the error but continue
                            print(f"Error creating slot: {e}")
                            continue
                        
                        # Move to next slot time
                        current_time = slot_end_time
                    
                    current_date += timedelta(days=1)
                    
        except Exception as e:
            raise ValidationError(f"Bulk slot creation failed: {str(e)}")
        
        # Return summary information
        return {
            'created': created_count,
            'skipped': skipped_count,
            'errors': error_count
        }
    
    def detect_session(self, start_time):
        """Automatically detect session based on start time"""
        if time(5, 0) <= start_time < time(12, 0):
            return Session.objects.filter(name='morning').first()  # type: ignore
        elif time(12, 0) <= start_time < time(17, 0):
            return Session.objects.filter(name='afternoon').first()  # type: ignore
        elif time(17, 0) <= start_time < time(21, 0):
            return Session.objects.filter(name='evening').first()  # type: ignore
        else:  # 21:00-05:00
            return Session.objects.filter(name='night').first()  # type: ignore
    
    def detect_day_type(self, date):
        """Automatically detect day type based on date"""
        weekday = date.weekday()
        if weekday < 5:  # Monday to Friday
            return DayType.objects.filter(name='weekday').first()  # type: ignore
        else:  # Saturday and Sunday
            return DayType.objects.filter(name='weekend').first()  # type: ignore
    
    def _ensure_session_daytype_objects(self):
        """Ensure that Session and DayType objects exist"""
        # Create default sessions if they don't exist
        sessions_data = [
            {'name': 'morning', 'start_time': time(5, 0), 'end_time': time(12, 0)},
            {'name': 'afternoon', 'start_time': time(12, 0), 'end_time': time(17, 0)},
            {'name': 'evening', 'start_time': time(17, 0), 'end_time': time(21, 0)},
            {'name': 'night', 'start_time': time(21, 0), 'end_time': time(5, 0)},
        ]
        
        for session_data in sessions_data:
            Session.objects.get_or_create(  # type: ignore
                name=session_data['name'],
                defaults={
                    'start_time': session_data['start_time'],
                    'end_time': session_data['end_time'],
                    'is_active': True
                }
            )
        
        # Create default day types if they don't exist
        day_types_data = [
            {'name': 'weekday', 'description': 'Monday to Friday pricing'},
            {'name': 'weekend', 'description': 'Saturday and Sunday pricing'},
        ]
        
        for day_type_data in day_types_data:
            DayType.objects.get_or_create(  # type: ignore
                name=day_type_data['name'],
                defaults={
                    'description': day_type_data['description'],
                    'is_active': True
                }
            )
    
    def _calculate_slot_end_time(self, start_time, duration_hours):
        """Calculate slot end time properly handling day overflow"""
        from datetime import datetime, timedelta
        
        # Convert time to datetime for easier calculation
        start_datetime = datetime.combine(date.today(), start_time)
        end_datetime = start_datetime + timedelta(hours=duration_hours)
        
        # Return the time part
        return end_datetime.time()
    
    def _slot_exists(self, turf, unit, date, start_time):
        """Check if a slot already exists"""
        return Slot.objects.filter(  # type: ignore
            turf=turf,
            unit=unit,
            date=date,
            start_time=start_time
        ).exists()
    
    def _calculate_slot_price(self, unit, session, day_type):
        """Calculate slot price from pricing matrix or use default"""
        if unit and session and day_type:
            # Try to get price from pricing matrix
            pricing = PricingMatrix.objects.filter(  # type: ignore
                unit=unit,
                session=session,
                day_type=day_type,
                is_active=True
            ).first()
            
            if pricing:
                return pricing.price
        
        # Fall back to turf default price
        return unit.turf.default_price_per_hour if unit and unit.turf else 0
    
    def get_urls(self):
        """Add custom URLs for AJAX requests"""
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('get-units/<int:turf_id>/', self.get_units_view, name='get_units'),
        ]
        return custom_urls + urls
    
    def get_units_view(self, request, turf_id):
        """AJAX view to get units for a specific turf"""
        try:
            units = TurfUnit.objects.filter(  # type: ignore
                turf_id=turf_id, 
                is_active=True
            ).values('id', 'name')
            return JsonResponse(list(units), safe=False)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

# Other admin registrations
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'full_name']
    list_filter = ['role']
    search_fields = ['user__username', 'user__email', 'full_name']
    ordering = ['user__username']

@admin.register(OwnerSignupRequest)
class OwnerSignupRequestAdmin(admin.ModelAdmin):
    list_display = ['business_name', 'full_name', 'email', 'city', 'area', 'status', 'created_at', 'reviewed_by']
    list_filter = ['status', 'created_at', 'experience_years', 'city']
    search_fields = ['business_name', 'full_name', 'email', 'username', 'city', 'area']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('username', 'full_name', 'email', 'phone')
        }),
        ('Business Details', {
            'fields': ('business_name', 'business_address', 'business_phone', 'business_email')
        }),
        ('Location Details', {
            'fields': ('city', 'area', 'pincode')
        }),
        ('Additional Information', {
            'fields': ('experience_years', 'description')
        }),
        ('Status & Review', {
            'fields': ('status', 'admin_notes', 'reviewed_by', 'reviewed_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['approve_requests', 'reject_requests']
    
    def approve_requests(self, request, queryset):
        for owner_request in queryset.filter(status=OwnerSignupRequest.STATUS_PENDING):
            owner_request.approve(request.user)
        self.message_user(request, f"Approved {queryset.count()} owner requests.")
    approve_requests.short_description = "Approve selected owner requests"
    
    def reject_requests(self, request, queryset):
        for owner_request in queryset.filter(status=OwnerSignupRequest.STATUS_PENDING):
            owner_request.reject(request.user, "Bulk rejected by admin")
        self.message_user(request, f"Rejected {queryset.count()} owner requests.")
    reject_requests.short_description = "Reject selected owner requests"

@admin.register(SportCategory)
class SportCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'hero_image_preview']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}
    ordering = ['name']
    
    def hero_image_preview(self, obj):
        if obj.hero_image:
            return format_html('<img src="{}" style="max-height: 50px; max-width: 100px;" />', obj.hero_image)
        return "No image"
    hero_image_preview.short_description = 'Hero Image'

@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ['name', 'start_time', 'end_time', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name']
    ordering = ['start_time']

@admin.register(DayType)
class DayTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name']
    ordering = ['name']

@admin.register(TurfUnit)
class TurfUnitAdmin(admin.ModelAdmin):
    list_display = ['turf', 'name', 'description', 'status_display', 'order']
    list_filter = ['turf', 'is_active']
    search_fields = ['turf__name', 'name', 'description']
    ordering = ['turf__name', 'order']
    autocomplete_fields = ['turf']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('turf', 'name', 'description', 'image'),
            'classes': ('wide',)
        }),
        ('Settings', {
            'fields': ('is_active', 'order'),
            'classes': ('wide',)
        }),
    )
    
    formfield_overrides = {
        models.TextField: {'widget': widgets.AdminTextareaWidget},
    }
    
    def status_display(self, obj):
        if obj.is_active:
            return format_html('<span style="color: green; font-weight: bold;">Active</span>')
        else:
            return format_html('<span style="color: red; font-weight: bold;">Inactive</span>')
    status_display.short_description = 'Status'
    status_display.admin_order_field = 'is_active'

@admin.register(PricingMatrix)
class PricingMatrixAdmin(admin.ModelAdmin):
    list_display = ['unit', 'session', 'day_type', 'price_display', 'status_display']
    list_filter = ['unit__turf', 'session', 'day_type', 'is_active']
    search_fields = ['unit__name', 'unit__turf__name']
    ordering = ['unit__turf__name', 'unit__name', 'session__name']
    autocomplete_fields = ['unit', 'session', 'day_type']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('unit', 'session', 'day_type'),
            'classes': ('wide',)
        }),
        ('Pricing', {
            'fields': ('price', 'is_active'),
            'classes': ('wide',)
        }),
    )
    
    formfield_overrides = {
        models.DecimalField: {'widget': widgets.AdminTextInputWidget},
    }
    
    def price_display(self, obj):
        if obj.price:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{}</span>', f"{obj.price:.2f}")
        return format_html('<span style="color: gray;">Not set</span>')
    price_display.short_description = 'Price'
    price_display.admin_order_field = 'price'
    
    def status_display(self, obj):
        if obj.is_active:
            return format_html('<span style="color: green; font-weight: bold;">Active</span>')
        else:
            return format_html('<span style="color: red; font-weight: bold;">Inactive</span>')
    status_display.short_description = 'Status'
    status_display.admin_order_field = 'is_active'

@admin.register(Turf)
class TurfAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'city', 'location', 'price_display', 'advance_percentage_display', 'main_image_preview', 'units_count', 'status_display']
    list_filter = ['owner', 'categories', 'city']
    search_fields = ['name', 'location', 'city', 'owner__username']
    filter_horizontal = ['categories']
    ordering = ['name']
    autocomplete_fields = ['owner']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'owner', 'description'),
            'classes': ('wide',)
        }),
        ('Location Details', {
            'fields': ('city', 'location', 'latitude', 'longitude'),
            'classes': ('wide',)
        }),
        ('Pricing & Categories', {
            'fields': ('default_price_per_hour', 'advance_payment_percentage', 'categories'),
            'classes': ('wide',)
        }),
        ('Media', {
            'fields': ('main_image',),
            'classes': ('wide',)
        }),
        ('Settings', {
            'fields': (),
            'classes': ('wide',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    formfield_overrides = {
        models.DecimalField: {'widget': widgets.AdminTextInputWidget},
        models.TextField: {'widget': widgets.AdminTextareaWidget},
    }
    
    def price_display(self, obj):
        if obj.default_price_per_hour:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{}/hr</span>', f"{obj.default_price_per_hour:.2f}")
        return format_html('<span style="color: gray;">Not set</span>')
    price_display.short_description = 'Price/Hour'
    price_display.admin_order_field = 'default_price_per_hour'
    
    def advance_percentage_display(self, obj):
        if obj.advance_payment_percentage:
            return format_html('<span style="color: orange; font-weight: bold;">{}%</span>', f"{obj.advance_payment_percentage:.1f}")
        return format_html('<span style="color: gray;">Not set</span>')
    advance_percentage_display.short_description = 'Advance %'
    advance_percentage_display.admin_order_field = 'advance_payment_percentage'
    
    def main_image_preview(self, obj):
        if obj.main_image:
            return format_html('<img src="{}" style="max-height: 50px; max-width: 100px; border-radius: 4px;" />', obj.main_image.url)
        return format_html('<span style="color: gray;">No image</span>')
    main_image_preview.short_description = 'Main Image'
    
    def units_count(self, obj):
        count = obj.turf_units.count()
        if count == 0:
            return format_html('<span style="color: red; font-weight: bold;">No Units</span>')
        elif count == 1:
            return format_html('<span style="color: orange; font-weight: bold;">1 Unit</span>')
        else:
            return format_html('<span style="color: green; font-weight: bold;">{} Units</span>', count)
    units_count.short_description = 'Units'
    
    def status_display(self, obj):
        # Since Turf model doesn't have is_active field, we'll show based on whether it has units
        if obj.turf_units.exists():
            return format_html('<span style="color: green; font-weight: bold;">Active</span>')
        else:
            return format_html('<span style="color: orange; font-weight: bold;">No Units</span>')
    status_display.short_description = 'Status'

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'reference', 'user', 'amount', 'currency', 'provider', 
        'status', 'created_at', 'expires_at'
    ]
    list_filter = ['status', 'provider', 'currency', 'created_at']
    search_fields = ['reference', 'user__username', 'external_payment_id']
    readonly_fields = ['created_at', 'updated_at', 'expires_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'provider', 'amount', 'currency', 'status')
        }),
        ('External References', {
            'fields': ('external_payment_id', 'reference')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'expires_at'),
            'classes': ('collapse',)
        }),
        ('Additional Data', {
            'fields': ('meta', 'error_message'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'turf_name', 'slot_date', 'slot_time', 
        'price_display', 'status_display', 'payment_status', 'created_at'
    ]
    list_filter = ['status', 'created_at', 'slot__turf', 'slot__date']
    search_fields = ['user__username', 'slot__turf__name', 'user__email']
    readonly_fields = ['created_at', 'updated_at', 'hold_expires_at']
    ordering = ['-created_at']
    autocomplete_fields = ['user', 'slot']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Booking Information', {
            'fields': ('user', 'slot', 'price', 'status'),
            'classes': ('wide',)
        }),
        ('Timing', {
            'fields': ('hold_expires_at',),
            'classes': ('wide',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    formfield_overrides = {
        models.DecimalField: {'widget': widgets.AdminTextInputWidget},
    }
    
    def turf_name(self, obj):
        return obj.slot.turf.name
    turf_name.short_description = 'Turf'
    turf_name.admin_order_field = 'slot__turf__name'
    
    def slot_date(self, obj):
        return obj.slot.date
    slot_date.short_description = 'Date'
    slot_date.admin_order_field = 'slot__date'
    
    def slot_time(self, obj):
        return f"{obj.slot.start_time} - {obj.slot.end_time}"
    slot_time.short_description = 'Time'
    
    def price_display(self, obj):
        if obj.price:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{}</span>', f"{obj.price:.2f}")
        return format_html('<span style="color: gray;">Not set</span>')
    price_display.short_description = 'Price'
    price_display.admin_order_field = 'price'
    
    def status_display(self, obj):
        status_colors = {
            'pending': 'orange',
            'confirmed': 'green',
            'cancelled': 'red',
            'completed': 'blue',
            'expired': 'gray'
        }
        color = status_colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.status.title()
        )
    status_display.short_description = 'Status'
    status_display.admin_order_field = 'status'
    
    def payment_status(self, obj):
        if obj.payment:
            status_colors = {
                'pending': 'orange',
                'processing': 'blue',
                'success': 'green',
                'failed': 'red',
                'cancelled': 'gray',
                'expired': 'darkred'
            }
            color = status_colors.get(obj.payment.status, 'black')
            return format_html(
                '<span style="color: {}; font-weight: bold;">{}</span>',
                color, obj.payment.status.title()
            )
        return format_html('<span style="color: gray;">No payment</span>')
    payment_status.short_description = 'Payment Status'

@admin.register(OtpToken)
class OtpTokenAdmin(admin.ModelAdmin):
    list_display = ['email', 'code', 'purpose', 'created_at']
    list_filter = ['purpose', 'created_at']
    search_fields = ['email', 'code']
    ordering = ['-created_at']
    readonly_fields = ['created_at']

@admin.register(MediaAsset)
class MediaAssetAdmin(admin.ModelAdmin):
    list_display = ['turf', 'uploaded_by', 'file_preview', 'caption', 'status', 'uploaded_at']
    list_filter = ['status', 'turf', 'uploaded_at']
    search_fields = ['turf__name', 'uploaded_by__username', 'caption']
    ordering = ['-uploaded_at']
    readonly_fields = ['uploaded_at']
    
    def file_preview(self, obj):
        if obj.is_image:
            return format_html('<img src="{}" style="max-height: 50px; max-width: 100px;" />', obj.file.url)
        elif obj.is_video:
            return format_html('<video width="100" height="50" controls><source src="{}" type="video/mp4"></video>', obj.file.url)
        else:
            return format_html('<a href="{}" target="_blank">Download File</a>', obj.file.url)
    file_preview.short_description = 'File Preview'
    
    actions = ['approve_media', 'reject_media']
    
    def approve_media(self, request, queryset):
        updated = queryset.filter(status=MediaAsset.Status.PENDING).update(status=MediaAsset.Status.APPROVED)
        self.message_user(request, f'Approved {updated} media assets.')
    approve_media.short_description = "Approve selected media"
    
    def reject_media(self, request, queryset):
        updated = queryset.filter(status=MediaAsset.Status.PENDING).update(status=MediaAsset.Status.REJECTED)
        self.message_user(request, f'Rejected {updated} media assets.')
    reject_media.short_description = "Reject selected media"

@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_active', 'promo_code', 'start_date', 'end_date']
    list_filter = ['is_active', 'start_date', 'end_date']
    search_fields = ['title', 'description', 'promo_code']
    readonly_fields = ['start_date']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'image', 'description')
        }),
        ('Promotion Details', {
            'fields': ('promo_code',)
        }),
        ('Status & Timing', {
            'fields': ('is_active', 'start_date', 'end_date')
        }),
    )


@admin.register(ContactQuery)
class ContactQueryAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "name", "email", "phone", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("subject", "name", "email", "phone", "message")
    ordering = ("-created_at",)
    actions = ["mark_viewed", "mark_closed"]

    def mark_viewed(self, request, queryset):
        updated = queryset.update(status='viewed')
        self.message_user(request, f"{updated} queries marked as viewed.")

    def mark_closed(self, request, queryset):
        updated = queryset.update(status='closed')
        self.message_user(request, f"{updated} queries marked as closed.")


@admin.register(AdvancePaymentPercentage)
class AdvancePaymentPercentageAdmin(admin.ModelAdmin):
    """Admin interface for Advance Payment Percentages"""
    list_display = ['turf', 'percentage', 'is_active', 'created_at', 'updated_at', 'created_by']
    list_filter = ['is_active', 'created_at', 'updated_at', 'created_by']
    search_fields = ['turf__name', 'turf__owner__username', 'turf__location']
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['percentage', 'is_active']
    ordering = ['turf__name']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('turf', 'percentage', 'is_active')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not change:  # If creating new object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(CustomerSupport)
class CustomerSupportAdmin(admin.ModelAdmin):
    """Admin interface for Customer Support tickets"""
    
    list_display = [
        'id', 'subject', 'name', 'email', 'category', 'priority', 
        'status', 'assigned_to', 'created_at', 'days_since_created'
    ]
    
    list_filter = [
        'status', 'priority', 'category', 'assigned_to', 'created_at'
    ]
    
    search_fields = [
        'subject', 'name', 'email', 'message', 'admin_response'
    ]
    
    readonly_fields = [
        'id', 'created_at', 'updated_at', 'resolved_at', 'ip_address', 
        'user_agent', 'days_since_created'
    ]
    
    fieldsets = (
        ('Ticket Information', {
            'fields': ('id', 'subject', 'message', 'category', 'priority', 'status')
        }),
        ('Customer Information', {
            'fields': ('name', 'email', 'phone', 'user', 'booking')
        }),
        ('Assignment & Response', {
            'fields': ('assigned_to', 'admin_response', 'resolution_notes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'resolved_at'),
            'classes': ('collapse',)
        }),
        ('Technical Details', {
            'fields': ('ip_address', 'user_agent'),
            'classes': ('collapse',)
        })
    )
    
    ordering = ['-created_at']
    
    list_per_page = 25
    
    actions = ['mark_as_in_progress', 'mark_as_resolved', 'assign_to_me']
    
    def days_since_created(self, obj):
        """Calculate days since ticket was created"""
        return obj.days_since_created
    days_since_created.short_description = 'Days Old'
    
    def mark_as_in_progress(self, request, queryset):
        """Mark selected tickets as in progress"""
        updated = queryset.update(
            status=CustomerSupport.STATUS_IN_PROGRESS,
            assigned_to=request.user
        )
        self.message_user(request, f'{updated} tickets marked as in progress.')
    mark_as_in_progress.short_description = 'Mark as In Progress'
    
    def mark_as_resolved(self, request, queryset):
        """Mark selected tickets as resolved"""
        from django.utils import timezone
        updated = queryset.update(
            status=CustomerSupport.STATUS_RESOLVED,
            resolved_at=timezone.now(),
            assigned_to=request.user
        )
        self.message_user(request, f'{updated} tickets marked as resolved.')
    mark_as_resolved.short_description = 'Mark as Resolved'
    
    def assign_to_me(self, request, queryset):
        """Assign selected tickets to current user"""
        updated = queryset.update(assigned_to=request.user)
        self.message_user(request, f'{updated} tickets assigned to you.')
    assign_to_me.short_description = 'Assign to Me'
    
    def get_queryset(self, request):
        """Custom queryset with annotations"""
        return super().get_queryset(request).select_related('assigned_to', 'user', 'booking')
    
    def save_model(self, request, obj, form, change):
        """Custom save logic"""
        if not change and not obj.assigned_to:
            # Auto-assign new tickets to current user if not already assigned
            obj.assigned_to = request.user
        
        super().save_model(request, obj, form, change)
        
        # Send email notification if admin response was added
        if obj.admin_response and obj.email:
            try:
                from .views_support import send_admin_response
                send_admin_response(obj)
            except Exception as e:
                self.message_user(request, f'Ticket updated but email failed: {e}', level='WARNING')


# Offline Booking Admin
@admin.register(OfflineBooking)
class OfflineBookingAdmin(admin.ModelAdmin):
    list_display = [
        'booking_reference', 'customer_name', 'customer_email', 
        'turf_name', 'slot_date', 'slot_time', 'total_amount', 
        'venue_payment', 'status', 'created_at'
    ]
    list_filter = ['status', 'created_at', 'slot__turf', 'owner']
    search_fields = ['booking_reference', 'customer_name', 'customer_email', 'customer_phone']
    readonly_fields = ['booking_reference', 'created_at', 'updated_at', 'confirmed_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Booking Information', {
            'fields': ('booking_reference', 'slot', 'owner', 'status')
        }),
        ('Customer Details', {
            'fields': ('customer_name', 'customer_email', 'customer_phone')
        }),
        ('Payment Details', {
            'fields': ('total_amount', 'online_payment', 'venue_payment')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'confirmed_at'),
            'classes': ('collapse',)
        }),
    )
    
    def turf_name(self, obj):
        return obj.slot.turf.name
    turf_name.short_description = 'Turf'
    
    def slot_date(self, obj):
        return obj.slot.date
    slot_date.short_description = 'Date'
    
    def slot_time(self, obj):
        return f"{obj.slot.start_time} - {obj.slot.end_time}"
    slot_time.short_description = 'Time'
    
    actions = ['confirm_bookings', 'cancel_bookings']
    
    def confirm_bookings(self, request, queryset):
        updated = 0
        for booking in queryset.filter(status='pending'):
            booking.confirm_booking()
            updated += 1
        self.message_user(request, f'{updated} offline bookings confirmed.')
    confirm_bookings.short_description = "Confirm selected bookings"
    
    def cancel_bookings(self, request, queryset):
        updated = 0
        for booking in queryset.filter(status__in=['pending', 'confirmed']):
            booking.cancel_booking()
            updated += 1
        self.message_user(request, f'{updated} offline bookings cancelled.')
    cancel_bookings.short_description = "Cancel selected bookings"


# Custom User Admin to display phone number from Profile
class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'
    fields = ('role', 'full_name', 'phone')


# Unregister the default User admin and register our custom one
admin.site.unregister(User)

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'get_phone', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'date_joined')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'profile__phone')
    ordering = ('username',)
    
    def get_phone(self, obj):
        """Get phone number from profile"""
        try:
            return obj.profile.phone if obj.profile.phone else '-'
        except Profile.DoesNotExist:
            return '-'
    get_phone.short_description = 'Phone Number'
    get_phone.admin_order_field = 'profile__phone'


# --------------------
# Review System Admin
# --------------------

@admin.register(TurfReview)
class TurfReviewAdmin(admin.ModelAdmin):
    list_display = [
        'turf', 'user', 'rating', 'is_verified', 
        'is_approved', 'is_featured', 'helpful_votes', 'created_at'
    ]
    list_filter = [
        'rating', 'is_verified', 'is_approved', 'is_featured', 
        'created_at', 'turf__city'
    ]
    search_fields = [
        'turf__name', 'user__username', 'user__email', 
        'comment'
    ]
    readonly_fields = ['created_at', 'updated_at', 'helpful_votes']
    list_editable = ['is_approved', 'is_featured']
    list_per_page = 25
    
    fieldsets = (
        ('Review Information', {
            'fields': ('turf', 'user', 'booking', 'rating', 'comment')
        }),
        ('Detailed Ratings', {
            'fields': ('facility_rating', 'cleanliness_rating', 'staff_rating', 'value_rating'),
            'classes': ('collapse',)
        }),
        ('Status & Moderation', {
            'fields': ('is_verified', 'is_approved', 'is_featured')
        }),
        ('Statistics', {
            'fields': ('helpful_votes', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('turf', 'user', 'booking')
    
    actions = ['approve_reviews', 'disapprove_reviews', 'feature_reviews', 'unfeature_reviews']
    
    def approve_reviews(self, request, queryset):
        """Approve selected reviews"""
        updated = queryset.update(is_approved=True)
        self.message_user(request, f'{updated} review(s) approved successfully.')
    approve_reviews.short_description = "Approve selected reviews"
    
    def disapprove_reviews(self, request, queryset):
        """Disapprove selected reviews"""
        updated = queryset.update(is_approved=False)
        self.message_user(request, f'{updated} review(s) disapproved successfully.')
    disapprove_reviews.short_description = "Disapprove selected reviews"
    
    def feature_reviews(self, request, queryset):
        """Feature selected reviews"""
        updated = queryset.update(is_featured=True)
        self.message_user(request, f'{updated} review(s) featured successfully.')
    feature_reviews.short_description = "Feature selected reviews"
    
    def unfeature_reviews(self, request, queryset):
        """Unfeature selected reviews"""
        updated = queryset.update(is_featured=False)
        self.message_user(request, f'{updated} review(s) unfeatured successfully.')
    unfeature_reviews.short_description = "Unfeature selected reviews"


@admin.register(ReviewHelpfulVote)
class ReviewHelpfulVoteAdmin(admin.ModelAdmin):
    list_display = ['review', 'user', 'created_at']
    list_filter = ['created_at']
    search_fields = ['review__turf__name', 'user__username', 'user__email']
    readonly_fields = ['created_at']
    list_per_page = 25
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('review__turf', 'user')


@admin.register(TwilioWhatsAppSettings)
class TwilioWhatsAppSettingsAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'whatsapp_number', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'whatsapp_number']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'is_active')
        }),
        ('Twilio Configuration', {
            'fields': ('account_sid', 'auth_token', 'whatsapp_number'),
            'description': 'Enter your Twilio Account SID, Auth Token, and WhatsApp number'
        }),
        ('Testing', {
            'fields': ('test_phone_number',),
            'description': 'Phone number for testing WhatsApp messages (include country code)'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        # Ensure only one active setting
        if obj.is_active:
            TwilioWhatsAppSettings.objects.filter(is_active=True).exclude(id=obj.id).update(is_active=False)
        super().save_model(request, obj, form, change)