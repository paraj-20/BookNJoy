from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.db.models import Sum
from django.contrib.admin import widgets
from django.db import models
from django.utils import timezone
from .models import PromotionCategory, PromoCode, PromoCodeUsage
from .forms import PromoCodeForm, PromotionCategoryForm

@admin.register(PromotionCategory)
class PromotionCategoryAdmin(admin.ModelAdmin):
    form = PromotionCategoryForm
    list_display = ['name', 'description', 'status_display', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description'),
            'classes': ('wide',)
        }),
        ('Appearance', {
            'fields': ('color', 'icon'),
            'classes': ('wide',)
        }),
        ('Settings', {
            'fields': ('is_active',),
            'classes': ('wide',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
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

@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    form = PromoCodeForm
    list_display = ['code', 'title', 'category', 'discount_display', 'status_display', 'usage_count', 'expires_at']
    list_filter = ['category', 'is_active', 'status', 'discount_type', 'created_at']
    search_fields = ['code', 'title', 'description']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at', 'total_uses', 'total_discount_given']
    autocomplete_fields = ['category', 'created_by']
    date_hierarchy = 'created_at'
    filter_horizontal = ['applicable_turfs', 'applicable_sport_categories']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'title', 'description', 'category'),
            'classes': ('wide',)
        }),
        ('Discount Settings', {
            'fields': ('discount_type', 'discount_value', 'max_discount', 'min_booking_amount'),
            'classes': ('wide',)
        }),
        ('Usage & Limits', {
            'fields': ('max_uses', 'max_uses_per_user', 'total_uses', 'total_discount_given'),
            'classes': ('wide',)
        }),
        ('Validity', {
            'fields': ('start_date', 'end_date', 'is_active', 'status'),
            'classes': ('wide',)
        }),
        ('Applicability', {
            'fields': ('applicable_turfs', 'applicable_sport_categories'),
            'classes': ('wide',)
        }),
        ('Admin', {
            'fields': ('created_by', 'admin_notes'),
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
    
    def discount_display(self, obj):
        if obj.discount_type == 'percentage':
            return format_html('<span style="color: green; font-weight: bold;">{}% off</span>', obj.discount_value)
        else:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{} off</span>', obj.discount_value)
    discount_display.short_description = 'Discount'
    
    def status_display(self, obj):
        if not obj.is_active:
            return format_html('<span style="color: red; font-weight: bold;">Inactive</span>')
        elif obj.is_expired:
            return format_html('<span style="color: orange; font-weight: bold;">Expired</span>')
        else:
            return format_html('<span style="color: green; font-weight: bold;">Active</span>')
    status_display.short_description = 'Status'
    
    def usage_count(self, obj):
        return obj.total_uses
    usage_count.short_description = 'Uses'
    
    def expires_at(self, obj):
        return obj.end_date.strftime('%Y-%m-%d %H:%M')
    expires_at.short_description = 'Expires'
    
    def save_model(self, request, obj, form, change):
        if not change:  # Creating new object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(PromoCodeUsage)
class PromoCodeUsageAdmin(admin.ModelAdmin):
    list_display = ['promo_code', 'user', 'booking', 'discount_amount_display', 'original_amount', 'final_amount', 'used_at']
    list_filter = ['used_at', 'promo_code__category', 'is_valid']
    search_fields = ['promo_code__code', 'user__username', 'booking__id']
    ordering = ['-used_at']
    readonly_fields = ['used_at']
    autocomplete_fields = ['promo_code', 'user', 'booking']
    date_hierarchy = 'used_at'
    
    fieldsets = (
        ('Usage Information', {
            'fields': ('promo_code', 'user', 'booking'),
            'classes': ('wide',)
        }),
        ('Discount Details', {
            'fields': ('original_amount', 'discount_amount', 'final_amount', 'is_valid', 'used_at'),
            'classes': ('wide',)
        }),
    )
    
    formfield_overrides = {
        models.DecimalField: {'widget': widgets.AdminTextInputWidget},
    }
    
    def discount_amount_display(self, obj):
        if obj.discount_amount:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{:.2f}</span>', obj.discount_amount)
        return format_html('<span style="color: gray;">—</span>')
    discount_amount_display.short_description = 'Discount Amount'
    discount_amount_display.admin_order_field = 'discount_amount'

