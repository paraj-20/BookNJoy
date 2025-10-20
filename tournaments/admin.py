from django.contrib import admin, messages
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from django.contrib.admin import widgets
from django.db import models
from .models import TournamentUnit, Tournament, TournamentRegistration, Payment

# ========= INLINE: TournamentRegistration under Tournament =========

class RegistrationInline(admin.TabularInline):
    model = TournamentRegistration
    extra = 0
    # include computed "is_confirmed" as readonly so it shows in the form
    readonly_fields = ('is_confirmed', 'payment', 'created_at')
    fields = ('team_name', 'captain_name', 'phone', 'email', 'is_confirmed', 'payment', 'created_at')
    can_delete = False
    
    formfield_overrides = {
        models.EmailField: {'widget': widgets.AdminEmailInputWidget},
        models.CharField: {'widget': widgets.AdminTextInputWidget},
    }

    @admin.display(boolean=True, description="Paid")
    def is_confirmed(self, obj):
        if getattr(obj, 'payment', None) and obj.payment.status == 'success':
            return format_html('<span style="color: green; font-weight: bold;">✓ Paid</span>')
        return format_html('<span style="color: red; font-weight: bold;">✗ Unpaid</span>')


# ========= ADMIN: TournamentUnit =========

@admin.register(TournamentUnit)
class TournamentUnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'turf', 'effective_price_display', 'status_display')
    list_filter = ('turf', 'is_active')
    search_fields = ('name', 'turf__name')
    autocomplete_fields = ('turf',)
    list_select_related = ('turf',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'turf', 'description'),
            'classes': ('wide',)
        }),
        ('Settings', {
            'fields': ('is_active',),
            'classes': ('wide',)
        }),
    )
    
    formfield_overrides = {
        models.TextField: {'widget': widgets.AdminTextareaWidget},
    }

    @admin.display(description="Price/hr")
    def effective_price_display(self, obj):
        price = obj.effective_price
        if price is not None:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{:.0f}</span>', float(price))
        return format_html('<span style="color: gray;">—</span>')
    
    @admin.display(description="Status")
    def status_display(self, obj):
        if obj.is_active:
            return format_html('<span style="color: green; font-weight: bold;">Active</span>')
        else:
            return format_html('<span style="color: red; font-weight: bold;">Inactive</span>')
    status_display.admin_order_field = 'is_active'


# ========= ADMIN: Payment (demo) =========

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('provider', 'reference', 'amount_display', 'currency', 'status_display', 'created_at')
    list_filter = ('provider', 'status', 'currency', 'created_at')
    search_fields = ('reference',)
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Payment Information', {
            'fields': ('provider', 'reference', 'amount', 'currency', 'status'),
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
    
    def amount_display(self, obj):
        if obj.amount:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{:.2f}</span>', obj.amount)
        return format_html('<span style="color: gray;">—</span>')
    amount_display.short_description = 'Amount'
    amount_display.admin_order_field = 'amount'
    
    def status_display(self, obj):
        status_colors = {
            'pending': 'orange',
            'processing': 'blue',
            'success': 'green',
            'failed': 'red',
            'cancelled': 'gray',
            'expired': 'darkred'
        }
        color = status_colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.status.title()
        )
    status_display.short_description = 'Status'
    status_display.admin_order_field = 'status'


# ========= ACTIONS: Tournament quick actions =========

@admin.action(description="Open registration")
def action_open_registration(modeladmin, request, queryset):
    updated = queryset.update(registration_open=True, status='published')
    messages.success(request, f"Opened registration for {updated} tournament(s).")

@admin.action(description="Close registration")
def action_close_registration(modeladmin, request, queryset):
    updated = queryset.update(registration_open=False, status='closed')
    messages.success(request, f"Closed registration for {updated} tournament(s).")

@admin.action(description="Mark as completed")
def action_mark_completed(modeladmin, request, queryset):
    updated = queryset.update(status='completed')
    messages.success(request, f"Marked {updated} tournament(s) as completed.")


# ========= ADMIN: Tournament =========

@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'turf', 'unit', 'start_date', 'end_date',
        'max_teams', 'entry_fee_display', 'status_display', 'registration_status', 'spots_left_display',
    )
    list_filter  = ('turf', 'unit', 'status', 'registration_open', 'start_date')
    search_fields = ('title', 'turf__name', 'unit__name')
    ordering = ('-start_date',)
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'start_date'
    autocomplete_fields = ('turf', 'unit', 'created_by')
    inlines = [RegistrationInline]
    actions = [action_open_registration, action_close_registration, action_mark_completed]
    readonly_fields = ('created_at', 'updated_at', 'spots_left_display')
    list_select_related = ('turf', 'unit')

    fieldsets = (
        ("Basics", {
            'fields': ('title', 'slug', 'short_description', 'description', 'banner'),
            'classes': ('wide',)
        }),
        ("Where & When", {
            'fields': ('turf', 'unit', ('start_date', 'end_date')),
            'classes': ('wide',)
        }),
        ("Rules & Contact", {
            'fields': ('rules', ('contact_phone', 'contact_email')),
            'classes': ('wide',)
        }),
        ("Registration & Fees", {
            'fields': (
                ('registration_open', 'status'),
                ('max_teams', 'entry_fee', 'prize_pool'),
                ('team_size_min', 'team_size_max'),
                'spots_left_display',
            ),
            'classes': ('wide',)
        }),
        ("Meta", {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    formfield_overrides = {
        models.DecimalField: {'widget': widgets.AdminTextInputWidget},
        models.TextField: {'widget': widgets.AdminTextareaWidget},
        models.EmailField: {'widget': widgets.AdminEmailInputWidget},
    }

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('turf', 'unit')

    @admin.display(description="Entry Fee")
    def entry_fee_display(self, obj):
        if obj.entry_fee:
            return format_html('<span style="color: green; font-weight: bold;">Rs.{:.0f}</span>', float(obj.entry_fee))
        return format_html('<span style="color: gray;">—</span>')
    entry_fee_display.admin_order_field = 'entry_fee'

    @admin.display(description="Spots Left")
    def spots_left_display(self, obj):
        # use model property but expose as admin method for reliability in list_display
        spots_left = obj.spots_left
        if spots_left > 5:
            return format_html('<span style="color: green; font-weight: bold;">{}</span>', spots_left)
        elif spots_left > 0:
            return format_html('<span style="color: orange; font-weight: bold;">{}</span>', spots_left)
        else:
            return format_html('<span style="color: red; font-weight: bold;">Full</span>')
    
    @admin.display(description="Status")
    def status_display(self, obj):
        status_colors = {
            'draft': 'gray',
            'published': 'green',
            'closed': 'red',
            'completed': 'blue',
            'cancelled': 'darkred'
        }
        color = status_colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.status.title()
        )
    status_display.admin_order_field = 'status'
    
    @admin.display(description="Registration")
    def registration_status(self, obj):
        if obj.registration_open:
            return format_html('<span style="color: green; font-weight: bold;">Open</span>')
        else:
            return format_html('<span style="color: red; font-weight: bold;">Closed</span>')
    registration_status.admin_order_field = 'registration_open'

    def save_model(self, request, obj, form, change):
        # Convenience: default created_by
        if not obj.created_by and request.user.is_authenticated:
            obj.created_by = request.user

        # Validation: dates and team sizes
        if obj.start_date and obj.end_date and obj.end_date < obj.start_date:
            raise ValidationError(_("End date cannot be before start date."))
        if obj.team_size_min and obj.team_size_max and obj.team_size_min > obj.team_size_max:
            raise ValidationError(_("Team size min cannot exceed max."))

        super().save_model(request, obj, form, change)
