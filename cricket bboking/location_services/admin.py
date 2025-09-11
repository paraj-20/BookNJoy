from django.contrib import admin
from django.utils.html import format_html
from django.contrib.admin import widgets
from django.db import models
from .models import UserLocation, City, DistancePreference

@admin.register(UserLocation)
class UserLocationAdmin(admin.ModelAdmin):
    list_display = ['user', 'city', 'coordinates_display', 'address_preview', 'last_updated']
    list_filter = ['city', 'last_updated']
    search_fields = ['user__username', 'user__email', 'city', 'address']
    readonly_fields = ['last_updated']
    ordering = ['-last_updated']
    autocomplete_fields = ['user']
    date_hierarchy = 'last_updated'
    
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'city'),
            'classes': ('wide',)
        }),
        ('Location Details', {
            'fields': ('latitude', 'longitude', 'address'),
            'classes': ('wide',)
        }),
        ('Timestamps', {
            'fields': ('last_updated',),
            'classes': ('collapse',)
        }),
    )
    
    formfield_overrides = {
        models.TextField: {'widget': widgets.AdminTextareaWidget},
        models.DecimalField: {'widget': widgets.AdminTextInputWidget},
    }
    
    def coordinates_display(self, obj):
        if obj.latitude and obj.longitude:
            return format_html(
                '<span style="color: blue; font-weight: bold;">{:.4f}, {:.4f}</span>',
                obj.latitude, obj.longitude
            )
        return format_html('<span style="color: gray;">Not set</span>')
    coordinates_display.short_description = 'Coordinates'
    
    def address_preview(self, obj):
        if obj.address:
            preview = obj.address[:50] + '...' if len(obj.address) > 50 else obj.address
            return format_html('<span title="{}">{}</span>', obj.address, preview)
        return format_html('<span style="color: gray;">No address</span>')
    address_preview.short_description = 'Address'

@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ['name', 'state', 'country', 'status_display']
    list_filter = ['state', 'country', 'is_active']
    search_fields = ['name', 'state', 'country']
    ordering = ['name']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'state', 'country'),
            'classes': ('wide',)
        }),
        ('Settings', {
            'fields': ('is_active',),
            'classes': ('wide',)
        }),
    )
    
    def status_display(self, obj):
        if obj.is_active:
            return format_html('<span style="color: green; font-weight: bold;">Active</span>')
        else:
            return format_html('<span style="color: red; font-weight: bold;">Inactive</span>')
    status_display.short_description = 'Status'
    status_display.admin_order_field = 'is_active'

@admin.register(DistancePreference)
class DistancePreferenceAdmin(admin.ModelAdmin):
    list_display = ['user', 'distance_display', 'created_at', 'updated_at']
    list_filter = ['max_distance_km', 'created_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-updated_at']
    autocomplete_fields = ['user']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('User & Distance', {
            'fields': ('user', 'max_distance_km'),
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
    
    def distance_display(self, obj):
        if obj.max_distance_km:
            return format_html('<span style="color: blue; font-weight: bold;">{} km</span>', obj.max_distance_km)
        return format_html('<span style="color: gray;">Not set</span>')
    distance_display.short_description = 'Max Distance'
    distance_display.admin_order_field = 'max_distance_km'
