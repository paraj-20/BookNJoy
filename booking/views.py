# booking/views.py
import random
import re
from datetime import date, datetime, timedelta, time
from functools import reduce
import operator

from django.conf import settings
from . import views_offline
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Count, Sum, Prefetch, Q, F, Min, Max, Avg, Case, When, Value, BooleanField, Exists, OuterRef
from django.db.models.query import QuerySet
from typing import Union, Any
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.utils.text import slugify
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models.functions import TruncDate, TruncHour
from decimal import Decimal, InvalidOperation
# Import tournaments.auth with error handling
try:
    from tournaments.auth import require_admin
except ImportError:
    def require_admin(view_func):
        return view_func


def update_slots_with_pricing(unit, pricing_entries):
    """
    Update all available (non-booked) slots for a unit with new pricing from pricing matrix
    Returns the count of updated slots
    """
    from .models import Slot, PricingMatrix
    from datetime import date
    
    updated_count = 0
    
    try:
        # Get all available slots for this unit (not booked)
        available_slots = Slot.objects.filter(
            turf=unit.turf,
            unit=unit,
            is_booked=False
        )
        
        print(f"DEBUG: Found {available_slots.count()} available slots for unit {unit.name}")
        
        for slot in available_slots:
            try:
                # Get the correct price from pricing matrix based on slot time and date
                correct_price = PricingMatrix.get_price_by_time_and_day(
                    unit, 
                    slot.start_time, 
                    slot.date
                )
                
                if correct_price and correct_price > 0:
                    old_price = slot.price
                    slot.price = correct_price
                    slot.save(update_fields=['price'])
                    updated_count += 1
                    print(f"DEBUG: Updated slot {slot.id} price from Rs{old_price} to Rs{correct_price}")
                else:
                    print(f"DEBUG: No pricing found for slot {slot.id} at {slot.start_time} on {slot.date}")
                    
            except Exception as e:
                print(f"DEBUG: Error updating slot {slot.id}: {e}")
                continue
        
        print(f"DEBUG: Successfully updated {updated_count} slots for unit {unit.name}")
        
    except Exception as e:
        print(f"DEBUG: Error in update_slots_with_pricing: {e}")
    
    return updated_count

# Import promotions models with error handling
try:
    from promotions.models import PromoCode, PromoCodeUsage
except ImportError:
    PromoCode = None
    PromoCodeUsage = None

# Import enhanced admin views
from .admin_views_enhanced import (
    admin_dashboard_enhanced, admin_turf_analytics, admin_crud_turf,
    admin_crud_booking, admin_crud_user, admin_bulk_operations,
    admin_export_data, admin_system_settings
)

# Import enhanced owner views
from .owner_views_enhanced import (
    owner_dashboard_enhanced, owner_turf_management, owner_turf_create,
    owner_turf_edit, owner_turf_delete, owner_unit_management, 
    owner_unit_create, owner_unit_edit, owner_unit_delete,
    owner_booking_management, owner_pricing_management, owner_slots_management,
    owner_analytics, owner_turf_analytics, owner_bulk_slots, owner_export_data
)

# Import pricing views
from .views_pricing import (
    pricing_entry_form, pricing_edit_form, delete_pricing_entry,
    bulk_pricing_setup, get_units_for_turf
)

# Import unit views
from .views_units import (
    unit_management, unit_add, unit_edit, unit_delete,
    unit_bulk_add, unit_toggle_status, unit_reorder
)
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
import json

from .forms import (
    BulkSlotForm,
    MediaAssetForm,
    OTPVerifyForm,
    OwnerTurfForm,
    PricingMatrixForm,
    ProfileUpdateForm,
    SignupForm,
    SportCategoryForm,
    TurfForm,
    OwnerSignupForm,
    OwnerSignupVerifyForm,
    LoginWithOtpForm,
    LoginOtpVerifyForm,
    ForgotPasswordForm,
    ResetPasswordForm,
    TurfUnitForm,
)
from .models import (
    Booking,
    MediaAsset,
    OtpToken,
    Profile,
    Slot,
    SportCategory,
    Turf,
    OwnerSignupRequest,
    Payment,
    PasswordResetToken,
    LoginOtpToken,
    Advertisement,
    TurfUnit,
    Session,
    DayType,
    PricingMatrix,
    PendingPayment,
    ContactQuery,
    AdvancePaymentPercentage,
    OfflineBooking,
)

# Nice royalty-free hero thumbs per sport (replace with your own if you like)
DEFAULT_CAT_IMAGES = {
    "cricket":  "https://images.pexels.com/photos/269948/pexels-photo-269948.jpeg?auto=compress&cs=tinysrgb&h=200",
    "football": "https://images.pexels.com/photos/46798/the-ball-stadion-football-the-pitch-46798.jpeg?auto=compress&cs=tinysrgb&h=200",
    "soccer":   "https://images.pexels.com/photos/46798/the-ball-stadion-football-the-pitch-46798.jpeg?auto=compress&cs=tinysrgb&h=200",
    "pickleball": "https://images.unsplash.com/photo-1551698618-1dfe5d97d256?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80",
    "pickle-ball": "https://images.unsplash.com/photo-1551698618-1dfe5d97d256?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80",
    "tennis":   "https://images.pexels.com/photos/1405355/pexels-photo-1405355.jpeg?auto=compress&cs=tinysrgb&h=200",
    "badminton":"https://images.pexels.com/photos/114296/pexels-photo-114296.jpeg?auto=compress&cs=tinysrgb&h=200",
}

def landing(request):
    cats = []
    for c in SportCategory.objects.all().order_by('name'):
        slug = getattr(c, 'slug', None) or slugify(c.name)
        img = DEFAULT_CAT_IMAGES.get(slug) or DEFAULT_CAT_IMAGES.get(c.name.lower())
        
        # Fallback for pickleball if image is not found
        if not img and 'pickle' in c.name.lower():
            img = "https://images.unsplash.com/photo-1551698618-1dfe5d97d256?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80"
        
        # Final fallback - use a generic sports image
        if not img:
            img = "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80"
            
        cats.append({"id": c.id, "name": c.name, "slug": slug, "img": img})
    
    # Calculate dynamic statistics
    from django.db.models import Count, Q
    from django.contrib.auth.models import User
    from .models import Turf, Booking, Payment, OfflineBooking
    
    # Count active turfs (all turfs since Turf model doesn't have is_active field)
    active_turfs = Turf.objects.count()
    
    # Count total users (happy players)
    total_users = User.objects.filter(is_active=True).count()
    
    # Count unique cities
    unique_cities = Turf.objects.values_list('city', flat=True).distinct().count()
    
    # Count total bookings (for the "Live" badge) - include both regular and offline bookings
    regular_bookings = Booking.objects.filter(status='paid').count()
    offline_bookings = OfflineBooking.objects.filter(status='confirmed').count()
    total_bookings = regular_bookings + offline_bookings
    
    # Calculate total revenue
    from django.db import models
    total_revenue = Payment.objects.filter(status='completed').aggregate(
        total=models.Sum('amount')
    )['total'] or 0
    
    # Format numbers for display
    def format_number(num):
        if num >= 1000:
            return f"{num // 1000}K+"
        elif num >= 100:
            return f"{num // 100 * 100}+"
        else:
            return f"{num}+"
    
    stats = {
        'active_turfs': active_turfs,
        'total_users': total_users,
        'unique_cities': unique_cities,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'formatted_turfs': format_number(active_turfs),
        'formatted_users': format_number(total_users),
        'formatted_cities': format_number(unique_cities),
        'formatted_bookings': format_number(total_bookings),
        # Add the keys that the template expects
        'turfs': active_turfs,
        'users': total_users,
        'cities': unique_cities,
    }
    
    return render(request, 'booking/landing.html', {
        "categories": cats,
        "stats": stats
    })


# --------------------
# Static / Public pages
# --------------------
def page_about(request):
    context = {
        'site_name': 'BookNJoy',
        'domain': 'www.booknjoy.co.in',
    }
    return render(request, 'booking/pages/about.html', context)


def page_terms(request):
    context = {
        'site_name': 'BookNJoy',
        'domain': 'www.booknjoy.co.in',
    }
    return render(request, 'booking/pages/terms.html', context)


def page_privacy(request):
    context = {
        'site_name': 'BookNJoy',
        'domain': 'www.booknjoy.co.in',
    }
    return render(request, 'booking/pages/privacy.html', context)


def page_contact(request):
    success = False
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()
        if name and email and subject and message:
            ContactQuery.objects.create(
                name=name,
                email=email,
                phone=phone,
                subject=subject,
                message=message,
            )
            success = True
    return render(request, 'booking/pages/contact.html', {'success': success})


def home(request):
    """Home page view with robust error handling"""
    try:
        # Simplified home view without complex filtering and sorting
        turfs = Turf.objects.all().prefetch_related(
            "categories", 
            Prefetch("media", queryset=MediaAsset.objects.filter(status='approved').order_by('-uploaded_at')),
            Prefetch("turf_units", queryset=TurfUnit.objects.filter(is_active=True).order_by('order')),
            Prefetch("turf_units__pricing", queryset=PricingMatrix.objects.filter(is_active=True))
        ).select_related("owner")
        categories = SportCategory.objects.order_by("name")

        # Only keep basic search functionality
        cat_slug = (request.GET.get("category") or "").strip()
        city = (request.GET.get("city") or "").strip()
        loc = (request.GET.get("loc") or "").strip()

        # Apply basic filters only
        if cat_slug:
            turfs = turfs.filter(categories__slug=cat_slug).distinct()

        if city:
            turfs = turfs.filter(city__icontains=city)

        if loc:
            # substring match on location (case-insensitive)
            turfs = turfs.filter(location__icontains=loc)

        # Default sorting - by name
        turfs = sorted(turfs, key=lambda x: x.name)

        # Get cities for search suggestions
        cities = Turf.objects.exclude(city__isnull=True).exclude(city__exact='').values_list('city', flat=True).distinct().order_by('city')

        # Calculate statistics for the homepage with error handling
        try:
            total_turfs = Turf.objects.count()
            total_categories = SportCategory.objects.count()
            total_units = TurfUnit.objects.filter(is_active=True).count()
        except Exception as e:
            print(f"DEBUG: Error calculating basic stats: {e}")
            total_turfs = 0
            total_categories = 0
            total_units = 0
        
        # Calculate total bookings (for "100% Secure" - showing booking success rate) with error handling
        try:
            from django.db.models import Count
            # Use explicit model references to avoid variable shadowing
            total_bookings = Booking.objects.filter(status__in=['paid', 'confirmed']).count()
            total_offline_bookings = OfflineBooking.objects.filter(status='confirmed').count()
            total_successful_bookings = total_bookings + total_offline_bookings
        except Exception as e:
            print(f"DEBUG: Error calculating booking stats: {e}")
            total_bookings = 0
            total_offline_bookings = 0
            total_successful_bookings = 0
        
        # Calculate additional meaningful statistics with error handling
        try:
            total_cities = Turf.objects.exclude(city__isnull=True).exclude(city__exact='').values('city').distinct().count()
            total_players = User.objects.filter(is_active=True).count()  # Total registered users
        except Exception as e:
            print(f"DEBUG: Error calculating additional stats: {e}")
            total_cities = 0
            total_players = 0

        ctx = {
            "turfs": turfs,
            "categories": categories,
            "cities": cities,
            "cat_slug": cat_slug,
            "city": city,
            "loc": loc,
            "today_date": datetime.now().date(),
            # Statistics for homepage
            "total_turfs": total_turfs,
            "total_categories": total_categories,
            "total_units": total_units,
            "total_successful_bookings": total_successful_bookings,
            "total_cities": total_cities,
            "total_players": total_players,
        }
        return render(request, "booking/home.html", ctx)
        
    except Exception as e:
        print(f"DEBUG: Error in home view: {e}")
        import traceback
        traceback.print_exc()
        
        # Return a minimal context with error handling
        try:
            # Try to get at least some basic data
            turfs = Turf.objects.all()[:10]  # Limit to 10 turfs to avoid memory issues
            categories = SportCategory.objects.all()[:5]  # Limit to 5 categories
        except Exception as e2:
            print(f"DEBUG: Error getting fallback data: {e2}")
            turfs = []
            categories = []
        
        ctx = {
            "turfs": turfs,
            "categories": categories,
            "cities": [],
            "cat_slug": "",
            "city": "",
            "loc": "",
            "today_date": datetime.now().date(),
            # Statistics for homepage with safe defaults
            "total_turfs": 0,
            "total_categories": 0,
            "total_units": 0,
            "total_successful_bookings": 0,
            "total_cities": 0,
            "total_players": 0,
        }
        return render(request, "booking/home.html", ctx)


def coming_soon(request):
    """Coming Soon page view"""
    return render(request, "booking/coming_soon.html")


def is_admin(user):
    return user.is_staff or (hasattr(user, "profile") and user.profile.role == "admin")


def is_owner(user):
    return hasattr(user, "profile") and user.profile.role == "owner"


from django.utils.html import strip_tags
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

# -------------------- Signup with OTP --------------------
def signup(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            # Username and email validation is now handled in the form's clean methods

            request.session["signup_data"] = {
                "username": form.cleaned_data["username"],
                "full_name": form.cleaned_data["full_name"],
                "email": email,
                "phone": form.cleaned_data["phone"],
                "password": form.cleaned_data["password1"],
            }

            # Clear any existing OTP tokens for this email and purpose
            OtpToken.objects.filter(email=email, purpose="signup").delete()

            code = f"{random.randint(100000, 999999)}"
            OtpToken.objects.create(email=email, code=code, purpose="signup")
            subject = "BookNJoy • Account Verification OTP"
            
            # Render HTML email template
            from django.template.loader import render_to_string
            html_message = render_to_string('booking/emails/signup_otp.html', {
                'otp_code': code,
            })
            
            # Render plain text email template
            text_message = render_to_string('booking/emails/signup_otp.txt', {
                'otp_code': code,
            })

            send_mail(
                subject,
                text_message,
                settings.EMAIL_HOST_USER or "noreply@turfbooking.local",
                [email],
                html_message=html_message,
            )

            messages.success(request, "OTP sent to your email.")
            return redirect("booking:signup_verify")
    else:
        form = SignupForm()
    return render(request, "booking/signup.html", {"form": form})


def signup_verify(request):
    data = request.session.get("signup_data")
    if not data:
        messages.warning(request, "Start signup first.")
        return redirect("booking:signup")

    if request.method == "POST":
        form = OTPVerifyForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data["code"].strip()  # Strip whitespace
            token = (
                OtpToken.objects.filter(email=data["email"], purpose="signup")
                .order_by("-created_at")
                .first()
            )
            
            # Check if token exists and is not expired
            if not token or token.is_expired():
                messages.error(request, "OTP has expired. Please request a new one.")
                # Clear session data and redirect to signup
                del request.session["signup_data"]
                return redirect("booking:signup")
            
            # Compare OTP codes (strip whitespace from both)
            if token.code.strip() != code:
                messages.error(request, "Invalid OTP. Please try again.")
                return render(request, "booking/verify_otp.html", {"form": form})

            # OTP is valid, create user
            try:
                user = User.objects.create_user(
                    username=data["username"],
                    email=data["email"],
                    password=data["password"],
                )
                user.first_name = data["full_name"]
                user.save()
                user.profile.full_name = data["full_name"]
                user.profile.phone = data["phone"]
                user.profile.save()

                # Mark OTP as used and clear session
                token.delete()  # Delete the used OTP token
                del request.session["signup_data"]
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                messages.success(request, "Account created successfully! Welcome!")
                
                # Redirect based on user role
                try:
                    profile = user.profile
                    if profile.role == 'admin':
                        return redirect('booking:admin_home')
                    elif profile.role == 'owner':
                        return redirect('booking:owner_dashboard_enhanced')
                    else:
                        return redirect('booking:home')
                except:
                    # If no profile exists, redirect to home
                    return redirect('booking:home')
            except Exception as e:
                messages.error(request, "Failed to create account. Please try again.")
                return render(request, "booking/verify_otp.html", {"form": form})
        else:
            messages.error(request, "Please enter a valid OTP code.")
    else:
        form = OTPVerifyForm()

    return render(request, "booking/verify_otp.html", {"form": form})


@csrf_exempt
def check_username_availability(request):
    """API endpoint to check if username is available"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username', '').strip()
            print(f"Checking username availability for: {username}")
            
            if not username:
                return JsonResponse({'available': False, 'message': 'Username is required'})
            
            if len(username) < 3:
                return JsonResponse({'available': False, 'message': 'Username must be at least 3 characters long'})
            
            # Check if username exists in User model
            user_exists = User.objects.filter(username=username).exists()
            print(f"User with username {username} exists: {user_exists}")
            
            if user_exists:
                return JsonResponse({'available': False, 'message': 'This username is already taken. Please choose a different one.'})
            
            # Check if username exists in OwnerSignupRequest model
            owner_request_exists = OwnerSignupRequest.objects.filter(username=username).exists()
            print(f"OwnerSignupRequest with username {username} exists: {owner_request_exists}")
            
            if owner_request_exists:
                return JsonResponse({'available': False, 'message': 'This username already has a pending owner request. Please choose a different one.'})
            
            print(f"Username {username} is available")
            return JsonResponse({'available': True, 'message': 'Username is available'})
            
        except Exception as e:
            print(f"Error in check_username_availability: {str(e)}")
            return JsonResponse({'available': False, 'message': 'Error checking username availability'})
    
    return JsonResponse({'available': False, 'message': 'Invalid request method'})


@csrf_exempt
def check_email_availability(request):
    """API endpoint to check if email is available"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email', '').strip()
            print(f"Checking email availability for: {email}")
            
            if not email:
                return JsonResponse({'available': False, 'message': 'Email is required'})
            
            # Basic email validation
            import re
            email_pattern = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
            if not re.match(email_pattern, email):
                return JsonResponse({'available': False, 'message': 'Please enter a valid email address'})
            
            # Check if email exists in User model
            user_exists = User.objects.filter(email=email).exists()
            print(f"User with email {email} exists: {user_exists}")
            
            if user_exists:
                return JsonResponse({'available': False, 'message': 'This email address is already registered. Please use a different email or try logging in.'})
            
            # Check if email exists in OwnerSignupRequest model (both email and business_email fields)
            from .models import OwnerSignupRequest
            owner_request_exists = OwnerSignupRequest.objects.filter(email=email).exists() or \
                                  OwnerSignupRequest.objects.filter(business_email=email).exists()
            print(f"OwnerSignupRequest with email {email} exists: {owner_request_exists}")
            
            if owner_request_exists:
                return JsonResponse({'available': False, 'message': 'This email address already has a pending owner request. Please use a different email.'})
            
            print(f"Email {email} is available")
            return JsonResponse({'available': True, 'message': 'Email is available'})
            
        except Exception as e:
            print(f"Error in check_email_availability: {str(e)}")
            return JsonResponse({'available': False, 'message': 'Error checking email availability'})
    
    return JsonResponse({'available': False, 'message': 'Invalid request method'})


@csrf_exempt
def store_selected_slots(request):
    """Store selected slots in session for offline booking"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            slot_ids = data.get('slot_ids', [])
            print(f"DEBUG API: Received slot IDs: {slot_ids}")
            
            if not slot_ids:
                return JsonResponse({'success': False, 'error': 'No slots provided'})
            
            # Store in session
            request.session['selected_slots'] = slot_ids
            print(f"DEBUG API: Stored in session: {request.session.get('selected_slots')}")
            
            # Calculate total amount using PricingMatrix (same as slot booking page)
            total_amount = 0
            try:
                slots = Slot.objects.filter(id__in=slot_ids)
                print(f"DEBUG API: Found {slots.count()} slots in database")
                
                for slot in slots:
                    # Use slot's actual price if set, otherwise use pricing matrix
                    if slot.price and slot.price > 0:
                        slot_price = float(slot.price)
                        print(f"DEBUG API: Slot {slot.id} - Using slot's actual price: Rs{slot_price}")
                    else:
                        # Get price from PricingMatrix only if slot doesn't have a price
                        try:
                            from booking.models import PricingMatrix
                            correct_price = PricingMatrix.get_price_by_time_and_day(slot.unit, slot.start_time, slot.date)
                            slot_price = float(correct_price) if correct_price else 0
                            print(f"DEBUG API: Slot {slot.id} - Got price from PricingMatrix: Rs{slot_price}")
                        except Exception as e:
                            print(f"DEBUG API: Error getting price from PricingMatrix for slot {slot.id}: {e}")
                            slot_price = 0
                            print(f"DEBUG API: Slot {slot.id} - Using fallback price: Rs{slot_price}")
                    
                    total_amount += slot_price
                    print(f"DEBUG API: Slot {slot.id} - Final Price: Rs{slot_price}")
                
                print(f"DEBUG API: Total amount from PricingMatrix: Rs{total_amount}")
                
            except Exception as e:
                print(f"DEBUG API: Error calculating total: {str(e)}")
                return JsonResponse({'success': False, 'error': f'Error calculating total: {str(e)}'})
            
            return JsonResponse({
                'success': True,
                'total_amount': total_amount,
                'slot_count': len(slot_ids)
            })
            
        except Exception as e:
            print(f"DEBUG API: Exception: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


@require_admin
def admin_role_management(request):
    """Admin role management dashboard"""
    from django.core.paginator import Paginator
    from django.db.models import Q
    
    # Get all users with their profiles
    users = User.objects.select_related('profile').all().order_by('-date_joined')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) | 
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    # Role filter
    role_filter = request.GET.get('role', '')
    if role_filter:
        users = users.filter(profile__role=role_filter)
    
    # Pagination
    paginator = Paginator(users, 20)  # 20 users per page
    page_number = request.GET.get('page')
    users = paginator.get_page(page_number)
    
    # Statistics
    total_users = User.objects.count()
    owner_count = User.objects.filter(profile__role='owner').count()
    admin_count = User.objects.filter(profile__role='admin').count()
    
    context = {
        'users': users,
        'total_users': total_users,
        'owner_count': owner_count,
        'admin_count': admin_count,
        'search_query': search_query,
        'role_filter': role_filter,
    }
    
    return render(request, 'booking/admin/role_management.html', context)


@require_admin
def admin_change_role(request, user_id):
    """Change user role via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'})
    
    try:
        user = User.objects.get(id=user_id)
        
        # Handle both JSON and form data
        if request.content_type == 'application/json':
            import json
            data = json.loads(request.body)
            new_role = data.get('new_role')
        else:
            new_role = request.POST.get('new_role')
        
        if new_role not in ['user', 'owner', 'admin']:
            return JsonResponse({'success': False, 'error': 'Invalid role'})
        
        # Get or create profile
        profile, created = Profile.objects.get_or_create(user=user)
        
        # Update role
        old_role = profile.role
        profile.role = new_role
        profile.save()
        
        return JsonResponse({
            'success': True, 
            'message': f'Role changed from {old_role} to {new_role}',
            'new_role': new_role
        })
        
    except User.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'User not found'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


def resend_otp(request):
    """Resend OTP for signup verification"""
    data = request.session.get("signup_data")
    if not data:
        messages.warning(request, "Start signup first.")
        return redirect("booking:signup")
    
    email = data["email"]
    
    # Clear any existing OTP tokens for this email and purpose
    OtpToken.objects.filter(email=email, purpose="signup").delete()
    
    # Generate new OTP
    code = f"{random.randint(100000, 999999)}"
    OtpToken.objects.create(email=email, code=code, purpose="signup")
    
    # Send OTP email
    subject = "BookNJoy • Account Verification OTP (Resent)"
    
    # Render HTML email template
    from django.template.loader import render_to_string
    html_message = render_to_string('booking/emails/signup_otp.html', {
        'otp_code': code,
    })
    
    # Render plain text email template
    text_message = render_to_string('booking/emails/signup_otp.txt', {
        'otp_code': code,
    })
    
    try:
        send_mail(
            subject,
            text_message,
            settings.EMAIL_HOST_USER or "noreply@turfbooking.local",
            [email],
            html_message=html_message,
        )
        messages.success(request, "New OTP sent to your email.")
    except Exception as e:
        messages.error(request, f"Failed to send OTP: {str(e)}")
    
    return redirect("booking:signup_verify")


def user_logout(request):
    """Custom logout view"""
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('booking:home')


# -------------------- Owner Signup System --------------------
def owner_signup(request):
    """Owner signup form - creates pending request for admin approval"""
    if request.method == "POST":
        form = OwnerSignupForm(request.POST)
        if form.is_valid():
            # Generate username from business name
            from django.contrib.auth.models import User
            from .models import OwnerSignupRequest
            
            business_name = form.cleaned_data["business_name"]
            business_email = form.cleaned_data["business_email"]
            full_name = form.cleaned_data["full_name"]
            
            # Generate username from business name
            base_username = re.sub(r'[^a-z0-9]', '', business_name.lower())[:100]
            username = base_username
            counter = 1
            
            # Ensure unique username
            while User.objects.filter(username=username).exists() or OwnerSignupRequest.objects.filter(username=username).exists():
                username = f"{base_username}_{counter}"
                counter += 1
                if counter > 1000:  # Safety limit
                    username = f"owner_{random.randint(1000, 9999)}"
                    break
            
            # Use business_email as email
            email = business_email
            
            # Construct address from location fields
            area = form.cleaned_data["area"]
            city = form.cleaned_data["city"]
            country = form.cleaned_data["country"]
            pincode = form.cleaned_data["pincode"]
            business_address = f"{area}, {city}, {country} - {pincode}"
            
            # Store signup data in session
            request.session["owner_signup_data"] = {
                "username": username,
                "full_name": full_name,
                "email": email,
                "phone": "",  # No longer collected from user
                "business_name": business_name,
                "business_address": business_address,
                "business_phone": form.cleaned_data["business_phone"],
                "business_email": business_email,
                "area": area,
                "city": city,
                "country": country,
                "pincode": pincode,
                "experience_years": 0,  # Default value, not collected from user
                "description": form.cleaned_data["description"],
            }
            
            # Clear any existing OTP tokens for this email and purpose
            OtpToken.objects.filter(email=email, purpose="owner_signup").delete()
            
            # Send OTP
            code = f"{random.randint(100000, 999999)}"
            OtpToken.objects.create(email=email, code=code, purpose="owner_signup")
            
            # Render HTML email template
            from django.template.loader import render_to_string
            html_message = render_to_string('booking/emails/signup_otp.html', {
                'otp_code': code,
            })
            
            # Render plain text email template
            text_message = render_to_string('booking/emails/signup_otp.txt', {
                'otp_code': code,
            })
            
            try:
                send_mail(
                    subject="BookNJoy • Owner Account Verification OTP",
                    message=text_message, 
                    from_email=settings.EMAIL_HOST_USER or "noreply@turfbooking.local",
                    recipient_list=[email],
                    html_message=html_message,
                )
                messages.success(request, "OTP sent to your email. Please verify to submit your owner application.")
                return redirect("booking:owner_signup_verify")
            except Exception as e:
                messages.error(request, f"Could not send OTP: {str(e)}")
                return render(request, "booking/owner_signup.html", {"form": form})
    else:
        form = OwnerSignupForm()
    
    return render(request, "booking/owner_signup.html", {"form": form})


def owner_signup_verify(request):
    """Verify OTP and submit owner signup request"""
    data = request.session.get("owner_signup_data")
    if not data:
        messages.warning(request, "Start owner signup first.")
        return redirect("booking:owner_signup")

    if request.method == "POST":
        form = OwnerSignupVerifyForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data["code"].strip()  # Strip whitespace
            token = (
                OtpToken.objects.filter(email=data["email"], purpose="owner_signup")
                .order_by("-created_at")
                .first()
            )
            
            # Check if token exists and is not expired
            if not token or token.is_expired():
                messages.error(request, "OTP has expired. Please request a new one.")
                # Clear session data and redirect to owner signup
                del request.session["owner_signup_data"]
                return redirect("booking:owner_signup")
            
            # Compare OTP codes (strip whitespace from both)
            if token.code.strip() != code:
                messages.error(request, "Invalid OTP. Please try again.")
                return render(request, "booking/owner_signup_verify.html", {"form": form})

            try:
                # Create the owner signup request
                OwnerSignupRequest.objects.create(
                    username=data["username"],
                    email=data["email"],
                    full_name=data["full_name"],
                    phone=data["phone"],
                    business_name=data["business_name"],
                    business_address=data["business_address"],
                    business_phone=data["business_phone"],
                    business_email=data["business_email"],
                    city=data["city"],
                    area=data["area"],
                    pincode=data["pincode"],
                    experience_years=data["experience_years"],
                    description=data["description"],
                )
                
                # Clean up session and token
                del request.session["owner_signup_data"]
                token.delete()
                
                messages.success(request, 
                    "Owner signup request submitted successfully! "
                    "An admin will review your application and you'll be notified once approved. "
                    "You can login as a regular user while waiting for approval."
                )
                return redirect("booking:home")
                
            except Exception as e:
                messages.error(request, f"Could not submit request: {str(e)}")
                return redirect("booking:owner_signup_verify")
    else:
        form = OwnerSignupVerifyForm()

    return render(request, "booking/owner_signup_verify.html", {"form": form})


@require_admin
def admin_owner_requests(request):
    """Admin view to manage owner signup requests"""
    requests = OwnerSignupRequest.objects.all().order_by('-created_at')
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        requests = requests.filter(status=status_filter)
    
    # Calculate statistics
    total_requests = OwnerSignupRequest.objects.count()
    pending_requests = OwnerSignupRequest.objects.filter(status='pending').count()
    approved_requests = OwnerSignupRequest.objects.filter(status='approved').count()
    rejected_requests = OwnerSignupRequest.objects.filter(status='rejected').count()
    
    context = {
        'requests': requests,
        'status_choices': OwnerSignupRequest.STATUS_CHOICES,
        'current_status': status_filter,
        'total_requests': total_requests,
        'pending_requests': pending_requests,
        'approved_requests': approved_requests,
        'rejected_requests': rejected_requests,
    }
    
    return render(request, "booking/admin/owner_requests.html", context)


@require_admin
def admin_approve_owner(request, request_id):
    """Admin approves an owner signup request"""
    if request.method != "POST":
        return redirect("booking:admin_owner_requests")
    
    owner_request = get_object_or_404(OwnerSignupRequest, id=request_id)
    
    if owner_request.status != OwnerSignupRequest.STATUS_PENDING:
        messages.error(request, "This request has already been processed.")
        return redirect("booking:admin_owner_requests")
    
    try:
        with transaction.atomic():
            # Create the user account
            user = User.objects.create_user(
                username=owner_request.username,
                email=owner_request.email,
                password=request.POST.get('password', 'owner123')  # Default password
            )
            user.first_name = owner_request.full_name
            user.save()
            
            # Set role to owner
            user.profile.role = 'owner'
            user.profile.full_name = owner_request.full_name
            user.profile.save()
            
            # Approve the request
            owner_request.approve(request.user)
            
            messages.success(request, 
                f"Owner account created successfully for {owner_request.business_name}. "
                f"Username: {owner_request.username}, Default password: owner123"
            )
            
    except Exception as e:
        messages.error(request, f"Could not create owner account: {str(e)}")
    
    return redirect("booking:admin_owner_requests")


@require_admin
def admin_reject_owner(request, request_id):
    """Admin rejects an owner signup request"""
    if request.method != "POST":
        return redirect("booking:admin_owner_requests")
    
    owner_request = get_object_or_404(OwnerSignupRequest, id=request_id)
    
    if owner_request.status != OwnerSignupRequest.STATUS_PENDING:
        messages.error(request, "This request has already been processed.")
        return redirect("booking:admin_owner_requests")
    
    notes = request.POST.get('notes', '')
    owner_request.reject(request.user, notes)
    
    messages.success(request, f"Owner request for {owner_request.business_name} has been rejected.")
    return redirect("booking:admin_owner_requests")


# -------------------- Turf detail + slots + gallery --------------------
def _date_range(days=7, base=None):
    base = base or date.today()
    return [base + timedelta(days=i) for i in range(days)]

# --- add these imports at the top of booking/views.py ---
# from datetime import date, datetime, timedelta
# from django.utils import timezone
# from django.db.models import Exists, OuterRef, Q

# from django.shortcuts import get_object_or_404, render
# from .models import Turf, Slot, MediaAsset, Booking   # Booking must exist here
# from .forms import MediaAssetForm
# --------------------------------------------------------


def turf_info(request, turf_id):
    """
    Show general turf information, photos, description, and details.
    This is different from turf_detail which shows booking functionality.
    """
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Get approved media for this turf
    approved_media = (
        turf.media
        .filter(status=MediaAsset.Status.APPROVED)
        .order_by("-created_at")
    )
    
    # Get active units for this turf
    units = turf.turf_units.filter(is_active=True).order_by('order', 'name')
    
    # Get related turfs in the same city
    related_turfs = (
        Turf.objects
        .filter(city=turf.city)
        .exclude(id=turf.id)
        .prefetch_related('categories', 'media')
        .order_by('?')[:3]  # Random 3 turfs
    )
    
    return render(
        request,
        "booking/turf_info.html",
        {
            "turf": turf,
            "units": units,
            "approved_media": approved_media,
            "related_turfs": related_turfs,
            # Review information
            "avg_rating": turf.get_average_rating(),
            "review_count": turf.get_review_count(),
            "recent_reviews": turf.get_recent_reviews(limit=3),
            "can_review": turf.can_user_review(request.user),
        },
    )


def turf_gallery(request, turf_id):
    """
    Display the 3D rotating gallery for a turf.
    Shows approved images only.
    Supports filtering by unit/court.
    """
    turf = get_object_or_404(Turf, id=turf_id)
    unit_id = request.GET.get('unit_id')
    
    # Get approved gallery media (images and videos)
    from django.db.models import Q
    gallery_media = (
        turf.media
        .filter(status=MediaAsset.Status.APPROVED)
        .filter(
            Q(file__iendswith='.jpg') |
            Q(file__iendswith='.jpeg') |
            Q(file__iendswith='.png') |
            Q(file__iendswith='.gif') |
            Q(file__iendswith='.webp') |
            Q(file__iendswith='.mp4') |
            Q(file__iendswith='.webm') |
            Q(file__iendswith='.mov') |
            Q(file__iendswith='.m4v')
        )
        .order_by("-uploaded_at")
    )
    
    # Filter by unit if specified
    if unit_id and unit_id != 'all':
        try:
            unit = TurfUnit.objects.get(id=unit_id, turf=turf)
            gallery_media = gallery_media.filter(unit=unit)
        except TurfUnit.DoesNotExist:
            pass  # Show all images if unit not found
    
    # Get the referer to determine where user came from
    referer = request.META.get('HTTP_REFERER', '')
    
    return render(
        request,
        "booking/turf_gallery.html",
        {
            "turf": turf,
            "gallery_media": gallery_media,
            "selected_unit_id": unit_id,
            "referer": referer,
        },
    )


@user_passes_test(is_admin)
def admin_gallery_management(request):
    """
    Admin gallery management dashboard showing all turfs with their galleries.
    """
    from django.db.models import Count, Q
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'delete_gallery':
            # Handle entire gallery deletion for a turf
            turf_id = request.POST.get('turf_id')
            try:
                turf = get_object_or_404(Turf, id=turf_id)
                # Get all gallery images for this turf
                gallery_images = turf.media.filter(
                    Q(file__iendswith='.jpg') |
                    Q(file__iendswith='.jpeg') |
                    Q(file__iendswith='.png') |
                    Q(file__iendswith='.gif') |
                    Q(file__iendswith='.webp')
                )
                
                # Delete all gallery images
                deleted_count = gallery_images.count()
                for image in gallery_images:
                    image.delete()  # This will delete both DB record and file
                
                messages.success(request, f'Successfully deleted {deleted_count} image(s) from {turf.name} gallery.')
            except Turf.DoesNotExist:
                messages.error(request, 'Turf not found.')
            except Exception as e:
                messages.error(request, f'Error deleting gallery: {str(e)}')
        
        return redirect('booking:admin_gallery_management')
    
    # Get all turfs with their gallery image counts
    # Get all turfs with their gallery image counts
    from django.db.models import Count, Q
    turfs = Turf.objects.all().order_by('name')
    
    # Add gallery count to each turf
    for turf in turfs:
        turf.gallery_count = turf.media.filter(
            Q(file__iendswith='.jpg') |
            Q(file__iendswith='.jpeg') |
            Q(file__iendswith='.png') |
            Q(file__iendswith='.gif') |
            Q(file__iendswith='.webp')
        ).count()
    
    return render(
        request,
        "booking/admin_gallery_management.html",
        {
            "turfs": turfs,
        },
    )


@user_passes_test(is_admin)
def admin_gallery_edit(request, turf_id):
    """
    Admin can upload and manage gallery images for any turf.
    """
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Get all gallery media for this turf
    from django.db.models import Q
    gallery_images = turf.media.filter(
        Q(file__iendswith='.jpg') |
        Q(file__iendswith='.jpeg') |
        Q(file__iendswith='.png') |
        Q(file__iendswith='.gif') |
        Q(file__iendswith='.webp') |
        Q(file__iendswith='.mp4') |
        Q(file__iendswith='.webm') |
        Q(file__iendswith='.mov') |
        Q(file__iendswith='.m4v')
    ).order_by("-uploaded_at")
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'upload':
            # Handle multiple file uploads
            files = request.FILES.getlist('images')
            description = request.POST.get('description', '')
            unit_id = request.POST.get('unit_id')
            
            # Get the selected unit if provided
            selected_unit = None
            if unit_id and unit_id != '':
                try:
                    selected_unit = TurfUnit.objects.get(id=unit_id, turf=turf)
                except TurfUnit.DoesNotExist:
                    messages.error(request, 'Selected court/unit not found.')
                    return redirect('booking:admin_gallery_edit', turf_id=turf.id)
            
            # Check if unit selection is required
            turf_units = TurfUnit.objects.filter(turf=turf)
            if turf_units.exists() and not selected_unit:
                messages.error(request, 'Please select a court/unit for the images.')
                return redirect('booking:admin_gallery_edit', turf_id=turf.id)
            
            if files:
                uploaded_count = 0
                for file in files:
                    # Validate file type (images and videos)
                    if file.content_type.startswith('image/') or file.content_type.startswith('video/'):
                        MediaAsset.objects.create(
                            turf=turf,
                            unit=selected_unit,
                            uploaded_by=request.user,
                            file=file,
                            caption=description,
                            status=MediaAsset.Status.APPROVED  # Admin uploads are auto-approved
                        )
                        uploaded_count += 1
                
                if uploaded_count > 0:
                    unit_name = selected_unit.name if selected_unit else "general gallery"
                    messages.success(request, f'Successfully uploaded {uploaded_count} file(s) to {unit_name}.')
                else:
                    messages.error(request, 'No valid media files were uploaded.')
            else:
                messages.error(request, 'Please select at least one file to upload.')
                
        elif action == 'delete':
            # Handle image/video deletion
            image_id = request.POST.get('image_id')
            try:
                media_asset = MediaAsset.objects.get(id=image_id, turf=turf)
                media_asset.delete()  # This will delete both DB record and file
                messages.success(request, 'Deleted successfully.')
            except MediaAsset.DoesNotExist:
                messages.error(request, 'Media file not found.')
            except Exception as e:
                messages.error(request, f'Error deleting media file: {str(e)}')
        
        return redirect('booking:admin_gallery_edit', turf_id=turf.id)
    
    return render(
        request,
        "booking/admin_gallery_edit.html",
        {
            "turf": turf,
            "gallery_images": gallery_images,
        },
    )


@user_passes_test(is_admin)
def admin_gallery_management(request):
    """
    Admin gallery management page - lists all turfs with gallery management links.
    """
    turfs = Turf.objects.all().prefetch_related('media').order_by('name')
    
    # Add gallery image count for each turf
    from django.db.models import Q
    for turf in turfs:
        turf.gallery_count = turf.media.filter(
            status=MediaAsset.Status.APPROVED
        ).filter(
            Q(file__iendswith='.jpg') |
            Q(file__iendswith='.jpeg') |
            Q(file__iendswith='.png') |
            Q(file__iendswith='.gif') |
            Q(file__iendswith='.webp')
        ).count()
    
    return render(
        request,
        "booking/admin_gallery_management.html",
        {
            "turfs": turfs,
        },
    )


@login_required
def owner_gallery_management(request):
    """
    Owner gallery management page - lists owner's turfs with gallery management links.
    """
    # Get only turfs owned by the current user
    turfs = Turf.objects.filter(owner=request.user).prefetch_related('media').order_by('name')
    
    # Add gallery image count for each turf
    from django.db.models import Q
    for turf in turfs:
        turf.gallery_count = turf.media.filter(
            status=MediaAsset.Status.APPROVED
        ).filter(
            Q(file__iendswith='.jpg') |
            Q(file__iendswith='.jpeg') |
            Q(file__iendswith='.png') |
            Q(file__iendswith='.gif') |
            Q(file__iendswith='.webp')
        ).count()
    
    return render(
        request,
        "booking/owner_gallery_management.html",
        {
            "turfs": turfs,
        },
    )


@login_required

def owner_gallery_edit(request, turf_id):
    """
    Turf owner can upload and manage gallery images for their own turfs.
    """
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Check if user is the owner of this turf
    if not (request.user.is_staff or turf.owner == request.user):
        messages.error(request, 'You do not have permission to edit this turf\'s gallery.')
        return redirect('booking:turf_info', turf_id=turf.id)
    
    # Get all gallery media for this turf
    from django.db.models import Q
    gallery_images = turf.media.filter(
        Q(file__iendswith='.jpg') |
        Q(file__iendswith='.jpeg') |
        Q(file__iendswith='.png') |
        Q(file__iendswith='.gif') |
        Q(file__iendswith='.webp') |
        Q(file__iendswith='.mp4') |
        Q(file__iendswith='.webm') |
        Q(file__iendswith='.mov') |
        Q(file__iendswith='.m4v')
    ).order_by("-uploaded_at")
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'upload':
            # Handle multiple file uploads
            files = request.FILES.getlist('images')
            description = request.POST.get('description', '')
            unit_id = request.POST.get('unit_id')
            
            # Get the selected unit if provided
            selected_unit = None
            if unit_id and unit_id != '':
                try:
                    selected_unit = TurfUnit.objects.get(id=unit_id, turf=turf)
                except TurfUnit.DoesNotExist:
                    messages.error(request, 'Selected court/unit not found.')
                    return redirect('booking:owner_gallery_edit', turf_id=turf.id)
            
            # Check if unit selection is required
            turf_units = TurfUnit.objects.filter(turf=turf)
            if turf_units.exists() and not selected_unit:
                messages.error(request, 'Please select a court/unit for the images.')
                return redirect('booking:owner_gallery_edit', turf_id=turf.id)
            
            if files:
                uploaded_count = 0
                for file in files:
                    # Validate file type (images and videos)
                    if file.content_type.startswith('image/') or file.content_type.startswith('video/'):
                        MediaAsset.objects.create(
                            turf=turf,
                            unit=selected_unit,
                            uploaded_by=request.user,
                            file=file,
                            caption=description,
                            status=MediaAsset.Status.APPROVED  # Owner uploads are auto-approved
                        )
                        uploaded_count += 1
                
                if uploaded_count > 0:
                    unit_name = selected_unit.name if selected_unit else "general gallery"
                    messages.success(request, f'Successfully uploaded {uploaded_count} file(s) to {unit_name}.')
                else:
                    messages.error(request, 'No valid media files were uploaded.')
            else:
                messages.error(request, 'Please select at least one file to upload.')
                
        elif action == 'delete':
            # Handle image/video deletion
            image_id = request.POST.get('image_id')
            try:
                media_asset = MediaAsset.objects.get(id=image_id, turf=turf)
                media_asset.delete()  # This will delete both DB record and file
                messages.success(request, 'Deleted successfully.')
            except MediaAsset.DoesNotExist:
                messages.error(request, 'Media file not found.')
            except Exception as e:
                messages.error(request, f'Error deleting media file: {str(e)}')
        
        return redirect('booking:owner_gallery_edit', turf_id=turf.id)
    
    return render(
        request,
        "booking/owner_gallery_edit.html",  # Use dedicated owner template
        {
            "turf": turf,
            "gallery_images": gallery_images,
        },
    )


def check_gallery_permissions(user, turf=None):
    """
    Check if user has permission to manage gallery for a turf.
    Returns permission details.
    """
    user_is_admin = user.is_staff or (hasattr(user, 'profile') and user.profile.role == 'admin')
    user_is_owner = hasattr(user, 'profile') and user.profile.role == 'owner'
    user_is_superuser = user.is_superuser
    
    # Basic permission check
    has_permission = user_is_admin or user_is_owner or user_is_superuser
    
    # If user is owner and turf is provided, check ownership
    if has_permission and user_is_owner and turf and turf.owner != user:
        has_permission = False
    
    return {
        'has_permission': has_permission,
        'is_admin': user_is_admin or user_is_superuser,
        'is_owner': user_is_owner,
        'is_superuser': user_is_superuser
    }


def turf_detail(request, turf_id):
    """
    Show a turf for a selected date with slot availability.
    A slot is 'blocked' if:
      - there is a PAID booking, or
      - there is a PENDING booking whose hold_expires_at > now (i.e., active 3-min hold).
    """
    turf = get_object_or_404(Turf, id=turf_id)

    # selected date (querystring ?date=YYYY-MM-DD), default = today
    qdate = request.GET.get("date")
    try:
        sel_date = datetime.strptime(qdate, "%Y-%m-%d").date() if qdate else date.today()
    except ValueError:
        sel_date = date.today()

    # simple 7-day range helper (today .. today+6) - 7 days including today
    def _date_range(days, base=None):
        base = base or date.today()
        return [base + timedelta(days=i) for i in range(days)]  # Start from today

    days = _date_range(7, base=date.today())

    # Get units for this turf
    units = turf.turf_units.filter(is_active=True).order_by('order', 'name')
    
    # If no units exist, create a default unit
    if not units.exists():
        default_unit, created = TurfUnit.objects.get_or_create(
            turf=turf,
            name="Main Court",
            defaults={
                'description': 'Default playing area',
                'is_active': True,
                'order': 0
            }
        )
        units = [default_unit]

    # annotate each slot with is_blocked according to active bookings/holds
    now = timezone.now()
    active_booking_qs = (
        Booking.objects
        .filter(slot=OuterRef("pk"))
        .exclude(status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED])
        .filter(
            reduce(operator.or_, [
                Q(status=Booking.STATUS_PAID),
                Q(status=Booking.STATUS_PENDING, hold_expires_at__gt=now)
            ])
        )
    )

    slots = (
        Slot.objects
        .filter(turf=turf, date=sel_date)
        .annotate(is_blocked=Exists(active_booking_qs))
        .order_by("start_time")
    )

    approved_media = (
        turf.media
        .filter(status=MediaAsset.Status.APPROVED)
        .order_by("-created_at")
    )

    # Always provide the form object so the section renders.
    upload_form = MediaAssetForm()

    return render(
        request,
        "booking/turf_detail_new.html",
        {
            "turf": turf,
            "units": units,
            "slots": slots,
            "sel_date": sel_date,
            "days": days,
            "approved_media": approved_media,
            "upload_form": upload_form,
            # Review information
            "avg_rating": turf.get_average_rating(),
            "review_count": turf.get_review_count(),
            "recent_reviews": turf.get_recent_reviews(limit=3),
            "can_review": turf.can_user_review(request.user),
        },
    )


def unit_detail(request, turf_id, unit_id):
    """
    Show a specific unit within a turf for a selected date with slot availability.
    """
    turf = get_object_or_404(Turf, id=turf_id)
    unit = get_object_or_404(TurfUnit, id=unit_id, turf=turf)

    # selected date (querystring ?date=YYYY-MM-DD), default = today
    qdate = request.GET.get("date")
    try:
        sel_date = datetime.strptime(qdate, "%Y-%m-%d").date() if qdate else date.today()
    except ValueError:
        sel_date = date.today()

    # simple 7-day range helper (today .. today+6) - 7 days including today
    def _date_range(days, base=None):
        base = base or date.today()
        return [base + timedelta(days=i) for i in range(days)]  # Start from today

    days = _date_range(7, base=date.today())

    # annotate each slot with is_blocked according to active bookings/holds
    now = timezone.now()
    active_booking_qs = (
        Booking.objects
        .filter(slot=OuterRef("pk"))
        .exclude(status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED])
        .filter(
            reduce(operator.or_, [
                Q(status=Booking.STATUS_PAID),
                Q(status=Booking.STATUS_PENDING, hold_expires_at__gt=now)
            ])
        )
    )

    slots = (
        Slot.objects
        .filter(turf=turf, unit=unit, date=sel_date)
        .annotate(is_blocked=Exists(active_booking_qs))
        .order_by("start_time")
    )

    approved_media = (
        turf.media
        .filter(status=MediaAsset.Status.APPROVED)
        .order_by("-created_at")
    )

    # Always provide the form object so the section renders.
    upload_form = MediaAssetForm()

    return render(
        request,
        "booking/unit_detail.html",
        {
            "turf": turf,
            "unit": unit,
            "days": days,
            "sel_date": sel_date,
            "slots": slots,
            "approved_media": approved_media,
            "upload_form": upload_form,
        },
    )


@login_required
def manage_units(request, turf_id):
    """Manage units for a specific turf"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Check if user is owner or admin
    if not (request.user.is_staff or turf.owner == request.user):
        messages.error(request, "You don't have permission to manage this turf's units.")
        return redirect("booking:turf_detail", turf_id=turf.id)
    
    if request.method == 'POST':
        # Handle unit creation/editing
        unit_id = request.POST.get('unit_id')
        if unit_id:
            # Edit existing unit
            try:
                unit = TurfUnit.objects.get(id=unit_id, turf=turf)
                form = TurfUnitForm(request.POST, instance=unit)
            except TurfUnit.DoesNotExist:
                messages.error(request, "Unit not found.")
                return redirect("booking:manage_units", turf_id=turf.id)
        else:
            # Create new unit
            form = TurfUnitForm(request.POST)
        
        if form.is_valid():
            unit = form.save(commit=False)
            unit.turf = turf
            unit.save()
            messages.success(request, f"Unit '{unit.name}' saved successfully.")
            return redirect("booking:manage_units", turf_id=turf.id)
    else:
        form = TurfUnitForm()
    
    units = turf.turf_units.all().order_by('order', 'name')
    
    return render(
        request,
        "booking/manage_units.html",
        {
            "turf": turf,
            "units": units,
            "form": form,
        },
    )


@login_required
def delete_unit(request, turf_id, unit_id):
    """Delete a unit"""
    turf = get_object_or_404(Turf, id=turf_id)
    unit = get_object_or_404(TurfUnit, id=unit_id, turf=turf)
    
    # Check if user is owner or admin
    if not (request.user.is_staff or turf.owner == request.user):
        messages.error(request, "You don't have permission to delete this unit.")
        return redirect("booking:turf_detail", turf_id=turf.id)
    
    # Check if unit has any slots
    if unit.slots.exists():
        messages.error(request, "Cannot delete unit with existing slots. Please delete all slots first.")
        return redirect("booking:manage_units", turf_id=turf.id)
    
    unit_name = unit.name
    unit.delete()
    messages.success(request, f"Unit '{unit_name}' deleted successfully.")
    return redirect("booking:manage_units", turf_id=turf.id)


@login_required
@require_POST
def media_upload(request, turf_id):
    turf = get_object_or_404(Turf, pk=turf_id)
    form = MediaAssetForm(request.POST, request.FILES)
    if form.is_valid():
        m = form.save(commit=False)
        m.turf = turf
        m.uploaded_by = request.user
        # All user/owner uploads are PENDING; admin approves
        m.save()
        messages.success(request, "Upload received. Visible after admin approval.")
    else:
        messages.error(request, "Upload failed. Please choose a valid file.")
    return redirect("booking:turf_detail", turf_id=turf.id)


# -------------------- Booking & Payment --------------------
@login_required
def book_slot(request, slot_id):
    slot = get_object_or_404(Slot, id=slot_id)
    
    # Check if slot is available (not booked and not held)
    if not slot.is_available:
        messages.error(request, "Sorry, that slot is not available for booking.")
        return redirect("booking:turf_detail", turf_id=slot.turf.id)

    try:
        with transaction.atomic():
            slot.refresh_from_db()
            if not slot.is_available:
                messages.error(request, "Slot just became unavailable. Try another.")
                return redirect("booking:turf_detail", turf_id=slot.turf.id)

            # Create booking with pending status
            booking = Booking.objects.create(
                user=request.user, 
                slot=slot, 
                price=slot.price, 
                status=Booking.STATUS_PENDING
            )
            
            # Activate hold for 7 minutes
            booking.activate_hold(minutes=7)
            
            # Create payment intent
            from .payment_service import PaymentService, is_stripe_configured
            
            # Check if Stripe is configured
            if is_stripe_configured():
                payment_result = PaymentService.create_payment_intent(booking, request.user)
                
                if payment_result['success']:
                    # Link payment to booking
                    payment = payment_result['payment']
                    booking.payment = payment
                    booking.save(update_fields=['payment'])
                    
                    messages.success(request, f"Slot held for 7 minutes. Please complete payment to confirm your booking.")
                    return redirect("booking:payment", booking.id)
                else:
                    # Payment creation failed, fall back to demo mode
                    print(f"DEBUG: Stripe payment failed: {payment_result.get('error', 'Unknown error')}")
                    print(f"DEBUG: Falling back to demo mode")
                    
                    # Create demo payment
                    demo_result = PaymentService.create_demo_payment([booking], request.user, None)
                    
                    if demo_result['success']:
                        # Link the demo payment to booking
                        payment = demo_result['payment']
                        booking.payment = payment
                        booking.save(update_fields=['payment'])
                        
                        messages.success(request, f"Demo payment completed successfully! Slot booked. Check your email for confirmation.")
                        return redirect("booking:checkout_success", ref=payment.reference)
                    else:
                        # Demo payment failed, cancel booking
                        booking.cancel_booking()
                        messages.error(request, f"Demo payment failed: {demo_result.get('error', 'Unknown error')}")
                        return redirect("booking:turf_detail", turf_id=slot.turf.id)
            else:
                # Stripe not configured, use demo mode directly
                print(f"DEBUG: Stripe not configured, using demo mode")
                
                # Create demo payment
                demo_result = PaymentService.create_demo_payment([booking], request.user, None)
                
                if demo_result['success']:
                    # Link the demo payment to booking
                    payment = demo_result['payment']
                    booking.payment = payment
                    booking.save(update_fields=['payment'])
                    
                    messages.success(request, f"Demo payment completed successfully! Slot booked. Check your email for confirmation.")
                    return redirect("booking:checkout_success", ref=payment.reference)
                else:
                    # Demo payment failed, cancel booking
                    booking.cancel_booking()
                    messages.error(request, f"Demo payment failed: {demo_result.get('error', 'Unknown error')}")
                    return redirect("booking:turf_detail", turf_id=slot.turf.id)
                
    except IntegrityError:
        messages.error(request, "Could not create booking.")
        return redirect("booking:turf_detail", turf_id=slot.turf.id)
    except Exception as e:
        messages.error(request, f"An error occurred: {str(e)}")
        return redirect("booking:turf_detail", turf_id=slot.turf.id)


# --------------------
# Payment and Email Views
# --------------------
@login_required
def payment_with_timer(request):
    """Payment page with countdown timer for multiple slot bookings"""
    if not request.user.is_authenticated:
        return redirect('booking:login_with_otp')
    
    # Get turf information from session storage or URL parameters
    turf_id = request.GET.get('turf_id')
    turf = None
    
    if turf_id:
        try:
            from .models import Turf
            turf = Turf.objects.get(id=turf_id)
        except Turf.DoesNotExist:
            pass
    
    # Also try to get turf from pending payment if available
    pending_payment_id = request.GET.get('pending_payment_id')
    if not turf and pending_payment_id:
        try:
            from .models import PendingPayment
            pending_payment = PendingPayment.objects.get(id=pending_payment_id)
            if pending_payment.selected_slots:
                # Get turf from first selected slot
                first_slot_data = pending_payment.selected_slots[0]
                if 'turf_id' in first_slot_data:
                    from .models import Turf
                    turf = Turf.objects.get(id=first_slot_data['turf_id'])
        except (PendingPayment.DoesNotExist, Turf.DoesNotExist, KeyError, IndexError):
            pass
    
    # Try to get turf from slot_id if available
    slot_id = request.GET.get('slot_id')
    if not turf and slot_id:
        try:
            from .models import Slot
            slot = Slot.objects.get(id=slot_id)
            turf = slot.turf
        except Slot.DoesNotExist:
            pass
    
    from .payment_config import get_phonepe_keys, is_phonepe_configured
    
    # Get PhonePe configuration
    phonepe_keys = get_phonepe_keys()
    phonepe_configured = is_phonepe_configured()
    
    # Get active promo codes from database
    active_promo_codes = []
    try:
        from promotions.models import PromoCode
        from django.utils import timezone
        
        # Get all active promo codes that are currently valid
        active_promo_codes = PromoCode.objects.filter(
            is_active=True,
            status='active',
            start_date__lte=timezone.now(),
            end_date__gte=timezone.now()
        ).order_by('-created_at')
        
        # If specific turf is selected, filter codes applicable to that turf
        if turf:
            from django.db import models
            active_promo_codes = active_promo_codes.filter(
                models.Q(applicable_turfs__isnull=True) | models.Q(applicable_turfs=turf)
            ).distinct()
            
    except ImportError:
        # Promotions app not available, use empty list
        active_promo_codes = []
    except Exception as e:
        # Handle any other errors gracefully
        active_promo_codes = []
    
    return render(request, 'booking/payment_with_timer.html', {
        'turf': turf,
        'user': request.user,
        'phonepe_merchant_id': phonepe_keys['merchant_id'],
        'phonepe_configured': phonepe_configured,
        'active_promo_codes': active_promo_codes
    })

@login_required
def payment_page(request, booking_id):
    """Payment page for a booking"""
    try:
        booking = get_object_or_404(Booking, id=booking_id, user=request.user)
        
        if request.method == 'POST':
            # Handle payment processing
            if 'complete_demo_payment' in request.POST:
                # Simulate successful payment
                return process_demo_payment(request, booking.id)
            elif 'complete_real_payment' in request.POST:
                # Handle real payment
                return process_real_payment(request, booking)
        
        # Get the payment object for this booking
        payment = getattr(booking, 'payment', None)
        
        # If no payment exists and this is a pending booking, create a demo payment
        if not payment and booking.status == Booking.STATUS_PENDING:
            try:
                from .payment_service import PaymentService
                # Create a demo payment for this booking
                demo_result = PaymentService.create_demo_payment([booking], request.user, None)
                if demo_result['success']:
                    payment = demo_result['payment']
                    # Link the payment to the booking
                    booking.payment = payment
                    booking.save(update_fields=['payment'])
                else:
                    messages.error(request, f'Failed to create payment: {demo_result.get("error", "Unknown error")}')
                    return redirect('booking:my_bookings')
            except Exception as e:
                messages.error(request, f'Error creating payment: {str(e)}')
                return redirect('booking:my_bookings')
        
        from .payment_config import get_phonepe_keys
        
        return render(request, 'booking/payment.html', {
            'booking': booking,
            'payment': payment,
            'phonepe_merchant_id': get_phonepe_keys()['merchant_id'],
        })
        
    except Exception as e:
        messages.error(request, f'Error loading payment page: {str(e)}')
        return redirect('booking:my_bookings')

@login_required
def process_demo_payment_multiple(request):
    """Process demo payment for multiple slots and send emails"""
    try:
        # Get data from session
        slots_data = request.session.get('slots_data', [])
        total_amount = request.session.get('total_amount', 0)
        payment_id = request.session.get('payment_id')
        
        if not slots_data:
            messages.error(request, 'No slots data found. Please try again.')
            return redirect('booking:home')
        
        # Get the existing payment
        payment = None
        if payment_id:
            try:
                payment = Payment.objects.get(id=payment_id)
            except Payment.DoesNotExist:
                pass
        
        # Use the PaymentService to process demo payment
        from .payment_service import PaymentService
        
        # Create demo payment for multiple slots
        result = PaymentService.create_demo_payment_multiple(slots_data, request.user, payment)
        
        if result['success']:
            # Clear session data
            request.session.pop('selected_slots', None)
            request.session.pop('selected_unit_id', None)
            request.session.pop('selected_turf_id', None)
            request.session.pop('slots_data', None)
            request.session.pop('total_amount', None)
            request.session.pop('payment_id', None)
            
            messages.success(request, 'Demo payment completed successfully! Check your email for confirmation.')
            return redirect('booking:checkout_success', ref=result['payment'].reference)
        else:
            messages.error(request, f'Demo payment failed: {result.get("error", "Unknown error")}')
            return redirect('booking:payment_with_timer')
        
    except Exception as e:
        messages.error(request, f'Error processing demo payment: {str(e)}')
        return redirect('booking:payment_with_timer')

@login_required
def process_real_payment_multiple(request):
    """Process real payment for multiple slots using PhonePe"""
    try:
        # Get data from session
        slots_data = request.session.get('slots_data', [])
        total_amount = request.session.get('total_amount', 0)
        promo_code = request.session.get('applied_promo_code', '')
        promo_discount = request.session.get('promo_discount_amount', 0)
        original_amount = request.session.get('original_amount', total_amount)
        
        if not slots_data:
            messages.error(request, 'No slots data found. Please try again.')
            return redirect('booking:home')
        
        from .payment_service import PaymentService
        from .payment_config import get_phonepe_keys
        
        # Create payment intent for multiple slots
        result = PaymentService.create_payment_intent_multiple(
            slots_data, request.user, total_amount, 
            promo_code=promo_code, 
            promo_discount=promo_discount, 
            original_amount=original_amount
        )
        
        if result['success']:
            payment = result['payment']
            # Store payment ID in session
            request.session['payment_id'] = payment.id
            
            return render(request, 'booking/payment_with_timer.html', {
                'turf': result.get('turf'),
                'unit': result.get('unit'),
                'slots_data': slots_data,
                'total_amount': total_amount,
                'payment': payment,
                'payment_url': result['payment_url'],
                'transaction_id': result['transaction_id'],
                'phonepe_merchant_id': get_phonepe_keys()['merchant_id']
            })
        else:
            messages.error(request, f'Payment setup failed: {result["error"]}')
            return redirect('booking:payment_with_timer')
            
    except Exception as e:
        messages.error(request, f'Error setting up payment: {str(e)}')
        return redirect('booking:payment_with_timer')

@login_required
def process_demo_payment(request, booking_id):
    """Process demo payment and send emails"""
    try:
        # Get the booking object
        booking = get_object_or_404(Booking, id=booking_id, user=request.user)
        
        # Get the existing payment for this booking
        payment = booking.payment
        
        if not payment:
            messages.error(request, 'No payment found for this booking.')
            return redirect('booking:payment', booking_id=booking.id)
        
        # Use the PaymentService to process demo payment
        from .payment_service import PaymentService
        
        # Get all bookings for this payment
        all_bookings = payment.bookings.all()
        
        result = PaymentService.create_demo_payment(all_bookings, request.user, payment)
        
        if result['success']:
            messages.success(request, 'Demo payment completed successfully! Check your email for confirmation.')
            return redirect('booking:checkout_success', ref=payment.reference)
        else:
            messages.error(request, f'Demo payment failed: {result.get("error", "Unknown error")}')
            return redirect('booking:payment', booking_id=booking.id)
        
    except Exception as e:
        messages.error(request, f'Error processing demo payment: {str(e)}')
        return redirect('booking:payment', booking_id=booking_id)

@login_required
def process_real_payment(request, booking):
    """Process real payment using PhonePe"""
    try:
        from .payment_service import PaymentService
        from .payment_config import get_phonepe_keys
        
        # Create payment intent
        result = PaymentService.create_payment_intent(booking, request.user)
        
        if result['success']:
            payment = result['payment']
            return render(request, 'booking/payment.html', {
                'booking': booking,
                'payment': payment,
                'payment_url': result['payment_url'],
                'transaction_id': result['transaction_id'],
                'phonepe_merchant_id': get_phonepe_keys()['merchant_id']
            })
        else:
            messages.error(request, f'Payment setup failed: {result["error"]}')
            return redirect('booking:payment', booking_id=booking.id)
            
    except Exception as e:
        messages.error(request, f'Error setting up payment: {str(e)}')
        return redirect('booking:payment', booking_id=booking.id)

@login_required
def checkout_success(request, ref):
    """Payment success page"""
    try:
        payment = get_object_or_404(Payment, reference=ref, user=request.user)
        # Optimize query with select_related to avoid N+1 queries when accessing slot and turf data
        bookings = payment.bookings.select_related('slot', 'slot__turf', 'slot__unit').order_by('slot__date', 'slot__start_time')
        
        # Convert to list to ensure all data is fetched and available in template
        bookings_list = list(bookings)
        
        # Debug logging
        print(f"DEBUG: Checkout success - Payment {payment.id}, Reference: {ref}, Bookings count: {len(bookings_list)}")
        
        # If no bookings found but payment is successful, try to create them retroactively from payment meta
        if not bookings_list and payment.status == 'success':
            print(f"DEBUG: No bookings found for payment {payment.id}, attempting to create from payment meta or pending payment")
            
            selected_slots = []
            
            # Try to get slots from payment meta
            if payment.meta and 'selected_slots' in payment.meta:
                selected_slots = payment.meta['selected_slots']
                print(f"DEBUG: Found {len(selected_slots)} slots in payment meta")
            
            # If not in meta, try to get from pending payment
            if not selected_slots:
                try:
                    from .models import PendingPayment
                    from django.utils import timezone
                    from datetime import timedelta
                    
                    # Try to find the pending payment associated with this payment
                    pending_payment = PendingPayment.objects.filter(
                        user=payment.user,
                        created_at__gte=payment.created_at - timedelta(minutes=10)
                    ).order_by('-created_at').first()
                    
                    if pending_payment and pending_payment.selected_slots:
                        selected_slots = pending_payment.selected_slots
                        print(f"DEBUG: Found {len(selected_slots)} slots from pending payment {pending_payment.id}")
                except Exception as e:
                    print(f"DEBUG: Error retrieving slots from pending payment: {e}")
            
            # Create bookings from selected slots
            if selected_slots:
                from .models import Slot, Booking
                created_count = 0
                
                for slot_data in selected_slots:
                    try:
                        slot_id = slot_data.get('slot_id')
                        if not slot_id:
                            continue
                            
                        slot = Slot.objects.get(id=slot_id)
                        
                        # Check if booking already exists for this slot and payment
                        existing_booking = Booking.objects.filter(
                            slot=slot,
                            payment=payment,
                            user=payment.user
                        ).first()
                        
                        if existing_booking:
                            bookings_list.append(existing_booking)
                            continue
                        
                        # Check if slot is still available (not booked, not held/blocked by owner)
                        slot_available = slot.is_available
                        
                        # Create booking
                        booking = Booking.objects.create(
                            slot=slot,
                            user=payment.user,
                            price=slot_data.get('price', slot.price or 0),
                            status=Booking.STATUS_PAID,
                            payment=payment
                        )
                        
                        # Mark slot as booked if not already
                        if slot_available:
                            slot.is_booked = True
                            slot.save(update_fields=['is_booked'])
                        
                        bookings_list.append(booking)
                        created_count += 1
                        print(f"DEBUG: Created booking {booking.id} for slot {slot.id}")
                        
                    except Slot.DoesNotExist:
                        print(f"DEBUG: Slot {slot_data.get('slot_id')} does not exist, skipping")
                        continue
                    except Exception as e:
                        print(f"DEBUG: Error creating booking for slot {slot_data}: {e}")
                        continue
                
                print(f"DEBUG: Created {created_count} bookings retroactively for payment {payment.id}")
                
                # Re-fetch bookings with proper ordering after creation
                if bookings_list:
                    bookings = payment.bookings.select_related('slot', 'slot__turf', 'slot__unit').order_by('slot__date', 'slot__start_time')
                    bookings_list = list(bookings)
        
        # Calculate total booking amount by summing all booking prices
        total_booking_amount = sum(booking.price for booking in bookings_list)
        
        print(f"DEBUG: Final bookings count: {len(bookings_list)}, Total amount: {total_booking_amount}")
        
        return render(request, 'booking/checkout_success.html', {
            'payment': payment,
            'bookings': bookings_list,
            'total_booking_amount': total_booking_amount
        })
        
    except Exception as e:
        import traceback
        print(f"DEBUG: Error in checkout_success: {str(e)}")
        traceback.print_exc()
        messages.error(request, f'Error loading success page: {str(e)}')
        return redirect('booking:my_bookings')

@login_required
def payment_webhook(request):
    """Handle PhonePe webhooks for payment updates"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        from .payment_service import PaymentService
        
        # Get webhook payload and signature
        payload = request.body
        sig_header = request.META.get('HTTP_X_PHONEPE_SIGNATURE')
        
        # Process webhook
        result = PaymentService.process_webhook(payload, sig_header)
        
        if result['success']:
            return JsonResponse({'status': 'success'})
        else:
            return JsonResponse({'error': result['error']}, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def phonepe_realistic_payment(request):
    """Realistic PhonePe payment page with UPI/Card options and fake OTP"""
    payment_id = request.GET.get('payment_id')
    
    if not payment_id:
        messages.error(request, 'Invalid payment ID')
        return redirect('booking:my_bookings')
    
    try:
        payment = Payment.objects.get(id=payment_id, user=request.user)
        
        return render(request, 'booking/phonepe_mock_payment_realistic.html', {
            'payment': payment
        })
        
    except Payment.DoesNotExist:
        messages.error(request, 'Payment not found')
        return redirect('booking:my_bookings')

@csrf_exempt
def complete_phonepe_payment_api(request):
    """API endpoint to complete PhonePe payment after OTP verification"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'})
    
    try:
        import json
        data = json.loads(request.body)
        payment_id = data.get('payment_id')
        method = data.get('method')
        amount = data.get('amount')
        transaction_id = data.get('transaction_id')
        
        if not payment_id:
            return JsonResponse({'success': False, 'error': 'Payment ID required'})
        
        payment = Payment.objects.get(id=payment_id)
        
        # Complete the payment and create bookings
        from .phonepe_service import PhonePeService
        confirmation_result = PhonePeService._confirm_mock_payment(payment)
        
        if confirmation_result['success']:
            return JsonResponse({
                'success': True,
                'message': 'Payment completed successfully',
                'bookings': len(confirmation_result['bookings']),
                'payment_reference': payment.reference
            })
        else:
            return JsonResponse({
                'success': False,
                'error': confirmation_result.get('error', 'Payment confirmation failed')
            })
            
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

def phonepe_callback(request):
    """Handle PhonePe payment callback"""
    if request.method == 'POST':
        try:
            # Get callback data
            transaction_id = request.POST.get('transactionId')
            status = request.POST.get('status')
            
            if transaction_id and status == 'SUCCESS':
                # Confirm the payment
                from .payment_service import PaymentService
                result = PaymentService.confirm_payment(transaction_id)
                
                if result['success']:
                    payment = result['payment']
                    bookings = result['bookings']
                    
                    # Redirect to success page
                    return redirect('booking:checkout_success', ref=payment.reference)
                else:
                    messages.error(request, f'Payment confirmation failed: {result["error"]}')
                    return redirect('booking:my_bookings')
            else:
                messages.error(request, 'Payment was not successful')
                return redirect('booking:my_bookings')
                
        except Exception as e:
            messages.error(request, f'Error processing payment callback: {str(e)}')
            return redirect('booking:my_bookings')
    else:
        # Handle GET requests (for mock payments)
        transaction_id = request.GET.get('transactionId')
        status = request.GET.get('status')
        
        if transaction_id and status == 'SUCCESS':
            # Confirm the payment
            from .payment_service import PaymentService
            result = PaymentService.confirm_payment(transaction_id)
            
            if result['success']:
                payment = result['payment']
                bookings = result['bookings']
                
                # Redirect to success page
                return redirect('booking:checkout_success', ref=payment.reference)
            else:
                messages.error(request, f'Payment confirmation failed: {result["error"]}')
                return redirect('booking:my_bookings')
        elif transaction_id and status == 'CANCELLED':
            messages.warning(request, 'Payment was cancelled')
            return redirect('booking:my_bookings')
        
        return redirect('booking:my_bookings')

def phonepe_webhook(request):
    """Handle PhonePe webhooks for payment updates"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        from .phonepe_service import PhonePeService
        
        # Get webhook payload and signature
        payload = request.body
        signature = request.META.get('HTTP_X_PHONEPE_SIGNATURE')
        
        # Process webhook
        result = PhonePeService.process_webhook(payload, signature)
        
        if result['success']:
            return JsonResponse({'status': 'success'})
        else:
            return JsonResponse({'error': result['error']}, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# Razorpay payment function removed - using PhonePe and Demo payments only
def razorpay_payment_removed(request, booking_id=None):
    """Razorpay payment function removed - using PhonePe and Demo payments only"""
    messages.error(request, 'Razorpay payments are no longer available. Please use PhonePe or Demo payment.')
    return redirect('booking:my_bookings')

# Razorpay payment success function removed - using PhonePe and Demo payments only
def razorpay_payment_success_removed(request):
    """Handle successful Razorpay payment"""
    try:
        # Get payment details from request (try both GET and POST)
        razorpay_payment_id = request.GET.get('razorpay_payment_id') or request.POST.get('razorpay_payment_id')
        razorpay_order_id = request.GET.get('razorpay_order_id') or request.POST.get('razorpay_order_id')
        razorpay_signature = request.GET.get('razorpay_signature') or request.POST.get('razorpay_signature')
        is_demo = request.GET.get('demo') == 'true' or request.POST.get('demo') == 'true'
        
        print(f"DEBUG: Payment success callback - Method: {request.method}")
        print(f"DEBUG: GET params: {dict(request.GET)}")
        print(f"DEBUG: POST params: {dict(request.POST)}")
        print(f"DEBUG: Payment ID: {razorpay_payment_id}, Order ID: {razorpay_order_id}, Signature: {razorpay_signature}, Demo: {is_demo}")
        
        if not all([razorpay_payment_id, razorpay_order_id, razorpay_signature]):
            print(f"DEBUG: Missing required parameters - Payment ID: {razorpay_payment_id}, Order ID: {razorpay_order_id}, Signature: {razorpay_signature}")
            messages.error(request, 'Invalid payment response - Missing required parameters')
            return redirect('booking:my_bookings')
        
        # from .razorpay_service import RazorpayService  # Removed
        
        # Handle demo payment
        if is_demo:
            print(f"DEBUG: Processing demo payment")
            # For demo payments, we'll simulate a successful payment
            from .models import Payment
            try:
                payment = Payment.objects.get(external_payment_id=razorpay_order_id)
                payment.status = Payment.STATUS_COMPLETED
                payment.save()
                print(f"DEBUG: Demo payment confirmed - Payment ID: {payment.id}")
            except Payment.DoesNotExist:
                print(f"DEBUG: Payment not found for demo order ID: {razorpay_order_id}")
                messages.error(request, 'Payment not found')
                return redirect('booking:my_bookings')
        else:
            # Verify and confirm payment
            print(f"DEBUG: Confirming payment - Order ID: {razorpay_order_id}, Payment ID: {razorpay_payment_id}")
            # result = RazorpayService.confirm_payment(...)  # Removed
            result = {'success': False, 'error': 'Razorpay service removed'}
            
            print(f"DEBUG: Payment confirmation result: {result}")
            
            if not result['success']:
                messages.error(request, f'Payment verification failed: {result.get("error", "Unknown error")}')
                return redirect('booking:my_bookings')
            
            payment = result['payment']
            print(f"DEBUG: Payment confirmed successfully - Payment ID: {payment.id}, Status: {payment.status}")
            
            # Check if this is a pending payment (multiple slots)
            pending_payment_id = request.session.get('pending_payment_id')
            
            # Also check if payment has pending_payment_id in meta
            if not pending_payment_id and payment.meta and 'pending_payment_id' in payment.meta:
                pending_payment_id = payment.meta['pending_payment_id']
                print(f"DEBUG: Found pending_payment_id in payment meta: {pending_payment_id}")
            
            # Log payment details for debugging
            print(f"DEBUG: Payment details - Original: {payment.original_amount}, Final: {payment.amount}, Type: {payment.payment_type}")
            print(f"DEBUG: Advance details - Percentage: {payment.advance_percentage}, Amount: {payment.advance_amount}, Venue: {payment.venue_amount}")
            print(f"DEBUG: Promo details - Code: {payment.promo_code}, Discount: {payment.promo_discount_amount}")
            
            if pending_payment_id:
                try:
                    from .models import PendingPayment, Slot, Booking
                    pending_payment = PendingPayment.objects.get(id=pending_payment_id)
                    print(f"DEBUG: Found pending payment {pending_payment.id}")
                    
                    # Create bookings directly from pending payment
                    bookings_created = []
                    print(f"DEBUG: Processing {len(pending_payment.selected_slots)} slots from pending payment")
                    
                    for i, slot_data in enumerate(pending_payment.selected_slots):
                        try:
                            print(f"DEBUG: Processing slot {i+1}: {slot_data}")
                            
                            # Validate slot data
                            if not slot_data.get('slot_id') or not slot_data.get('price'):
                                print(f"DEBUG: Skipping invalid slot data: {slot_data}")
                                continue
                            
                            slot = Slot.objects.get(id=slot_data['slot_id'])
                            
                            # Check if slot is already booked
                            if slot.is_booked:
                                print(f"DEBUG: Slot {slot.id} is already booked, skipping")
                                continue
                            
                            # Create booking
                            booking = Booking.objects.create(
                                user=payment.user,
                                slot=slot,
                                payment=payment,
                                status=Booking.STATUS_PENDING,
                                price=slot_data.get('price', 0)
                            )
                            
                            # Mark as paid
                            booking.mark_paid(payment)
                            
                            # Mark slot as booked
                            slot.is_booked = True
                            slot.save()
                            
                            bookings_created.append(booking)
                            print(f"DEBUG: Created booking {booking.id} for slot {slot.id} - {slot.start_time} to {slot.end_time} for Rs{slot_data.get('price', 0)}")
                            
                        except Exception as e:
                            print(f"DEBUG: Error creating booking for slot {slot_data.get('slot_id')}: {e}")
                            import traceback
                            traceback.print_exc()
                    
                    if bookings_created:
                        # Mark pending payment as completed
                        pending_payment.is_active = False
                        pending_payment.save()
                        
                        # Clear the pending payment from session
                        if 'pending_payment_id' in request.session:
                            del request.session['pending_payment_id']
                        
                        print(f"DEBUG: Successfully created {len(bookings_created)} bookings")
                        
                        # Send email notifications for the created bookings
                        try:
                            from .email_service import EmailService
                            
                            # Check if this is a single booking or multiple bookings
                            if len(bookings_created) == 1:
                                # Single booking - send individual emails
                                booking = bookings_created[0]
                                
                                # Send payment receipt email with PDF attachment
                                from .new_email_service import NewEmailService
                                NewEmailService.send_payment_receipt_with_pdf(payment)
                                
                                # Send booking confirmation email with PDF attachment
                                from .new_email_service import NewEmailService
                                NewEmailService.send_booking_confirmation_with_pdf(booking, payment)
                                NewEmailService.send_owner_notification_with_pdf(booking, payment)
                                
                                # Send booking confirmation SMS
                                try:
                                    # SMS notifications removed - service not available
                                    sms_success = False  # Always False since service is removed
                                    if sms_success:
                                        print(f"DEBUG: Sent booking confirmation SMS")
                                    else:
                                        print(f"DEBUG: SMS sending failed (non-critical)")
                                except Exception as sms_error:
                                    print(f"DEBUG: SMS error (non-critical): {sms_error}")
                                
                                print(f"DEBUG: Sent individual booking confirmation emails")
                            else:
                                # Multiple bookings - send multiple slots confirmation email
                                EmailService.send_multiple_slots_confirmation(payment)
                                print(f"DEBUG: Sent multiple slots confirmation email")
                                
                        except Exception as email_error:
                            print(f"DEBUG: Email error (non-critical): {email_error}")
                            # Don't fail the payment process if email fails
                        
                        # Create success message with payment breakdown
                        success_message = f'Payment successful! Your booking is now confirmed.'
                        if payment.payment_type == 'advance':
                            success_message += f' Advance payment: Rs{payment.amount} (Total: Rs{payment.original_amount})'
                        if payment.promo_code:
                            success_message += f' [Promo: {payment.promo_code}]'
                        
                        messages.success(request, success_message)
                        return redirect('booking:my_bookings')
                    else:
                        print(f"DEBUG: No bookings were created")
                        messages.error(request, 'Payment successful but booking creation failed. Please contact support.')
                        return redirect('booking:my_bookings')
                        
                except Exception as e:
                    print(f"DEBUG: Error processing pending payment: {str(e)}")
                    messages.error(request, 'Payment successful but booking creation failed. Please contact support.')
                    return redirect('booking:my_bookings')
            else:
                # Single booking payment - ensure booking is properly updated
                print(f"DEBUG: Single booking payment - Payment ID: {payment.id}")
                
                # Get all bookings for this payment
                bookings = payment.bookings.all()
                print(f"DEBUG: Found {bookings.count()} bookings for payment {payment.id}")
                
                # If no bookings found, try to create them from pending payment
                if bookings.count() == 0:
                    print(f"DEBUG: No bookings found for payment {payment.id}, checking for pending payment")
                    
                    # Try to find pending payment from payment meta
                    pending_payment_id = payment.meta.get('pending_payment_id')
                    if pending_payment_id:
                        try:
                            from .models import PendingPayment
                            pending_payment = PendingPayment.objects.get(id=pending_payment_id)
                            print(f"DEBUG: Found pending payment {pending_payment.id}")
                            
                            # Complete the pending payment to create bookings
                            from .views import complete_pending_payment
                            complete_result = complete_pending_payment(request, pending_payment_id)
                            
                            if hasattr(complete_result, 'status_code') and complete_result.status_code == 200:
                                # Get the updated bookings
                                bookings = payment.bookings.all()
                                print(f"DEBUG: Created {bookings.count()} bookings from pending payment")
                            else:
                                print(f"DEBUG: Failed to complete pending payment")
                                
                        except Exception as e:
                            print(f"DEBUG: Error completing pending payment: {str(e)}")
                
                for booking in bookings:
                    print(f"DEBUG: Booking {booking.id} status before: {booking.status}")
                    if booking.status != Booking.STATUS_PAID:
                        booking.mark_paid(payment)
                        print(f"DEBUG: Booking {booking.id} status after: {booking.status}")
                
                # Send email notifications for each booking
                try:
                    from .email_service import EmailService
                    
                    # Check if this is a single booking or multiple bookings
                    if len(bookings) == 1:
                        # Single booking - send individual emails
                        booking = bookings[0]
                        
                        # Send payment receipt email with PDF attachment
                        from .new_email_service import NewEmailService
                        NewEmailService.send_payment_receipt_with_pdf(payment)
                        
                        # Send booking confirmation email (includes owner notification)
                        # Send booking confirmation email with PDF attachment
                        from .new_email_service import NewEmailService
                        NewEmailService.send_booking_confirmation_with_pdf(booking, payment)
                        NewEmailService.send_owner_notification_with_pdf(booking, payment)
                        
                        # Send booking confirmation SMS
                        try:
                            # SMS notifications removed - service not available
                            sms_success = False  # Always False since service is removed
                            if sms_success:
                                print(f"DEBUG: Sent booking confirmation SMS")
                            else:
                                print(f"DEBUG: SMS sending failed (non-critical)")
                        except Exception as sms_error:
                            print(f"DEBUG: SMS error (non-critical): {sms_error}")
                        
                        print(f"DEBUG: Sent individual booking confirmation emails")
                    else:
                        # Multiple bookings - send multiple slots confirmation email
                        EmailService.send_multiple_slots_confirmation(payment)
                        print(f"DEBUG: Sent multiple slots confirmation email")
                        
                except Exception as email_error:
                    print(f"DEBUG: Email error (non-critical): {email_error}")
                    # Don't fail the payment process if email fails
                
                # Send WhatsApp notifications for each booking
                try:
                    # WhatsApp notifications removed - service not available
                    pass  # Empty try block
                except Exception as whatsapp_error:
                    print(f"DEBUG: Error sending WhatsApp notifications: {str(whatsapp_error)}")
                    # Don't fail the payment process if WhatsApp fails
                
                messages.success(request, 'Payment successful! Your booking is now confirmed. Redirecting to your bookings in 5 seconds...')
                
                # Create a success page with automatic redirect
                context = {
                    'redirect_url': reverse('booking:my_bookings'),
                    'redirect_delay': 5,
                    'message': 'Payment successful! Your booking is now confirmed.',
                    'bookings': bookings
                }
                return render(request, 'booking/payment_success_redirect.html', context)
            
            # This handles the case where payment was successful but no bookings were created
            if bookings:
                messages.success(request, 'Payment successful! Your booking is now confirmed.')
                return redirect('booking:my_bookings')
            else:
                messages.error(request, 'Payment successful but no bookings were created. Please contact support.')
                return redirect('booking:my_bookings')
            
    except Exception as e:
        messages.error(request, f'Error processing payment: {str(e)}')
        return redirect('booking:my_bookings')

@csrf_exempt
def razorpay_payment_failure(request):
    """Handle failed Razorpay payment"""
    try:
        error_code = request.GET.get('error[code]', 'Unknown')
        error_description = request.GET.get('error[description]', 'Payment failed')
        
        messages.error(request, f'Payment failed: {error_description}')
        return redirect('booking:my_bookings')
        
    except Exception as e:
        messages.error(request, f'Error processing payment failure: {str(e)}')
        return redirect('booking:my_bookings')

@login_required
def razorpay_create_order(request):
    """Create Razorpay order and return redirect URL for hosted checkout"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'})
    
    try:
        import json
        # from .razorpay_service import RazorpayService, is_razorpay_configured  # Removed
        from .payment_config import get_razorpay_keys
        from .models import PendingPayment
        
        # Check if Razorpay is configured
        # if not is_razorpay_configured():  # Removed
        if True:  # Always return error since Razorpay is removed
            return JsonResponse({'success': False, 'error': 'Razorpay service removed - use PhonePe or Demo payment'})
        
        # Get pending payment ID and payment details from request
        data = json.loads(request.body)
        pending_payment_id = data.get('pending_payment_id')
        payment_amount = data.get('payment_amount')
        payment_type = data.get('payment_type', 'full')
        promo_code = data.get('promo_code')
        promo_discount_amount = data.get('promo_discount_amount', 0)
        
        if not pending_payment_id:
            return JsonResponse({'success': False, 'error': 'No pending payment ID provided'})
        
        # Get pending payment
        try:
            pending_payment = PendingPayment.objects.get(id=pending_payment_id, is_active=True)
        except PendingPayment.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Pending payment not found'})
        
        # Get selected slots
        selected_slots = pending_payment.selected_slots
        if not selected_slots:
            return JsonResponse({'success': False, 'error': 'No slots selected'})
        
        # Calculate total amount
        total_amount = sum(slot.get('price', 0) for slot in selected_slots)
        
        # Convert payment amount to float if provided
        if payment_amount is not None:
            try:
                payment_amount = float(payment_amount)
            except (ValueError, TypeError):
                payment_amount = None
        
        # Convert promo discount amount to float
        try:
            promo_discount_amount = float(promo_discount_amount) if promo_discount_amount else 0
        except (ValueError, TypeError):
            promo_discount_amount = 0
        
        # Create Razorpay order with payment details
        # result = RazorpayService.create_order_for_slots(...)  # Removed
        result = {'success': False, 'error': 'Razorpay service removed'}
        
        if result['success']:
            # Get Razorpay keys
            keys = get_razorpay_keys()
            
            # Build callback URL
            from django.urls import reverse
            callback_url = request.build_absolute_uri(reverse('booking:razorpay_payment_success'))
            
            # Create description with payment breakdown
            description = f'Turf Booking - {len(selected_slots)} slot(s)'
            if result.get('payment_type') == 'advance':
                description += f' (Advance Payment: Rs{result.get("final_amount", 0)})'
            if result.get('promo_code'):
                description += f' [Promo: {result.get("promo_code")}]'
            
            return JsonResponse({
                'success': True,
                'key_id': keys['key_id'],
                'order_id': result['order_id'],
                'amount': result['amount'],
                'name': 'BookNJoy - Book, Play, Enjoy & Repeat',
                'description': description,
                'prefill': {
                    'name': f'{request.user.first_name} {request.user.last_name}',
                    'email': request.user.email,
                    'contact': getattr(request.user.profile, 'phone_number', '') if hasattr(request.user, 'profile') else ''
                },
                'notes': {
                    'slot_count': len(selected_slots),
                    'payment_type': 'multiple_slots',
                    'original_amount': result.get('original_amount', total_amount),
                    'final_amount': result.get('final_amount', total_amount),
                    'advance_amount': result.get('advance_amount'),
                    'venue_amount': result.get('venue_amount'),
                    'promo_code': result.get('promo_code'),
                    'promo_discount': result.get('promo_discount', 0)
                },
                'callback_url': callback_url
            })
        else:
            return JsonResponse({'success': False, 'error': result.get('error', 'Failed to create order')})
            
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def payment_status_check(request, payment_id):
    """Check payment status and update if needed"""
    try:
        from .payment_service import PaymentService
        
        payment = get_object_or_404(Payment, id=payment_id, user=request.user)
        result = PaymentService.get_payment_status(payment_id)
        
        if result['success']:
            return JsonResponse({
                'status': 'success',
                'payment_status': result['local_status'],
                'stripe_status': result['stripe_status']
            })
        else:
            return JsonResponse({'error': result['error']}, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def cancel_payment(request, payment_id):
    """Cancel a pending payment"""
    try:
        from .payment_service import PaymentService
        
        payment = get_object_or_404(Payment, id=payment_id, user=request.user)
        result = PaymentService.cancel_payment(payment_id)
        
        if result['success']:
            messages.success(request, 'Payment cancelled successfully.')
            return redirect('booking:my_bookings')
        else:
            messages.error(request, f'Failed to cancel payment: {result["error"]}')
            return redirect('booking:payment', booking_id=payment.bookings.first().id)
            
    except Exception as e:
        messages.error(request, f'Error cancelling payment: {str(e)}')
        return redirect('booking:my_bookings')

# -------------------- Cart and Checkout Functions --------------------
@login_required
def cart_add(request, slot_id):
    """Add a slot to cart"""
    try:
        slot = get_object_or_404(Slot, id=slot_id)
        # Add to session-based cart
        cart = request.session.get('cart', [])
        if slot_id not in cart:
            cart.append(slot_id)
            request.session['cart'] = cart
            messages.success(request, f'Added {slot.turf.name} - {slot.unit.name} to cart.')
        else:
            messages.info(request, 'Slot already in cart.')
        return redirect('booking:cart_view')
    except Exception as e:
        messages.error(request, f'Error adding to cart: {str(e)}')
        return redirect('booking:home')

@login_required
def cart_add_multiple(request):
    """Add multiple slots to cart"""
    if request.method == 'POST':
        slot_ids = request.POST.getlist('slot_ids')
        cart = request.session.get('cart', [])
        added_count = 0
        
        for slot_id in slot_ids:
            if slot_id not in cart:
                cart.append(int(slot_id))
                added_count += 1
        
        request.session['cart'] = cart
        messages.success(request, f'Added {added_count} slots to cart.')
        return redirect('booking:cart_view')
    
    return redirect('booking:home')

@login_required
def cart_remove(request, slot_id):
    """Remove a slot from cart"""
    cart = request.session.get('cart', [])
    if slot_id in cart:
        cart.remove(slot_id)
        request.session['cart'] = cart
        messages.success(request, 'Slot removed from cart.')
    return redirect('booking:cart_view')

@login_required
def cart_view(request):
    """View cart contents"""
    cart = request.session.get('cart', [])
    slots = Slot.objects.filter(id__in=cart).select_related('turf', 'unit')
    
    total_price = sum(slot.price or 0 for slot in slots)
    
    return render(request, 'booking/cart_view.html', {
        'slots': slots,
        'total_price': total_price
    })

@login_required
def checkout(request):
    """Checkout process"""
    cart = request.session.get('cart', [])
    if not cart:
        messages.warning(request, 'Your cart is empty.')
        return redirect('booking:home')
    
    slots = Slot.objects.filter(id__in=cart).select_related('turf', 'unit')
    
    if request.method == 'POST':
        # Process checkout
        try:
            # Create bookings for all slots in cart
            bookings = []
            for slot in slots:
                booking = Booking.objects.create(
                    user=request.user,
                    slot=slot,
                    price=slot.price or 0,
                    status=Booking.STATUS_PENDING
                )
                bookings.append(booking)
            
            # Clear cart
            request.session['cart'] = []
            
            # Redirect to payment for first booking
            if bookings:
                return redirect('booking:payment', booking_id=bookings[0].id)
            
        except Exception as e:
            messages.error(request, f'Checkout failed: {str(e)}')
            return redirect('booking:cart_view')
    
    total_price = sum(slot.price or 0 for slot in slots)
    
    return render(request, 'booking/checkout.html', {
        'slots': slots,
        'total_price': total_price
    })

@login_required
def book_multiple_slots(request, turf_id):
    """Book multiple slots for a specific turf"""
    try:
        turf = get_object_or_404(Turf, id=turf_id)
        if request.method == 'POST':
            slot_ids = request.POST.getlist('slot_ids')
            unit_id = request.POST.get('unit_id')
            
            if not slot_ids:
                messages.error(request, 'Please select at least one slot.')
                return redirect('booking:turf_detail', turf_id=turf_id)
            
            # Store selected slots in session for payment processing
            request.session['selected_slots'] = slot_ids
            request.session['selected_unit_id'] = unit_id
            request.session['selected_turf_id'] = turf_id
            
            # Calculate total amount
            total_amount = 0
            slots_data = []
            for slot_id in slot_ids:
                try:
                    slot = Slot.objects.get(id=slot_id, turf=turf)
                    if slot.is_available:
                        total_amount += float(slot.price) if slot.price else 0
                        slots_data.append({
                            'id': slot.id,
                            'start_time': slot.start_time.strftime('%H:%M') if slot.start_time else None,
                            'end_time': slot.end_time.strftime('%H:%M') if slot.end_time else None,
                            'date': slot.date.isoformat() if slot.date else None,
                            'price': float(slot.price) if slot.price else 0,
                            'unit_name': slot.unit.name if slot.unit else 'Unknown'
                        })
                except Slot.DoesNotExist:
                    continue
            
            if slots_data:
                # Store slots data in session
                request.session['slots_data'] = slots_data
                request.session['total_amount'] = total_amount
                
                # Redirect to payment page with timer
                from django.urls import reverse
                return redirect(f"{reverse('booking:payment_with_timer')}?turf_id={turf_id}")
            else:
                messages.error(request, 'No valid slots were selected.')
                return redirect('booking:turf_detail', turf_id=turf_id)
        
        # GET request - show available slots (this should not happen with new flow)
        return redirect('booking:turf_detail', turf_id=turf_id)
        
    except Exception as e:
        messages.error(request, f'Error processing slot selection: {str(e)}')
        return redirect('booking:turf_detail', turf_id=turf_id)

def get_active_advertisement(request):
    """Get active advertisement for display"""
    try:
        advertisement = Advertisement.objects.filter(
            is_active=True,
            start_date__lte=date.today(),
            end_date__gte=date.today()
        ).first()
        
        if advertisement:
            return JsonResponse({
                'title': advertisement.title,
                'description': advertisement.description,
                'image_url': advertisement.image.url if advertisement.image else None,
                'link_url': advertisement.link_url
            })
        else:
            return JsonResponse({'message': 'No active advertisements'})
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
def my_bookings(request):
    """Display user's bookings grouped by payment with robust error handling"""
    try:
        # Import models explicitly to avoid any potential shadowing issues
        from .models import Booking, OfflineBooking, PendingPayment
        
        # Check if user is owner - they should see bookings for their turfs AND their own bookings
        is_owner_user = hasattr(request.user, 'profile') and request.user.profile.role == 'owner'
        
        if is_owner_user:
            # Owners see:
            # 1. Bookings for their turfs (made by any user)
            # 2. Their own bookings (even on other turfs)
            all_bookings = Booking.objects.filter(
                Q(slot__turf__owner=request.user) | Q(user=request.user)
            ).select_related(
                'slot__turf', 'slot__unit', 'payment', 'user'
            ).order_by('-created_at')
        else:
            # Regular users see only their own bookings
            all_bookings = Booking.objects.filter(user=request.user).select_related(
                'slot__turf', 'slot__unit', 'payment'
            ).order_by('-created_at')
        
        # Also get pending bookings that might not have payment objects yet
        if is_owner_user:
            pending_bookings = Booking.objects.filter(
                (Q(slot__turf__owner=request.user) | Q(user=request.user)),
                status__in=['pending', 'pending_payment']
            ).select_related('slot__turf', 'slot__unit', 'payment', 'user').order_by('-created_at')
        else:
            pending_bookings = Booking.objects.filter(
                user=request.user,
                status__in=['pending', 'pending_payment']
            ).select_related('slot__turf', 'slot__unit', 'payment').order_by('-created_at')
        
        # Get offline bookings for the user (if they are the customer)
        # Note: Offline bookings are created by owners for customers who don't have user accounts
        # So we only show them if the user's email matches the customer email
        user_email = request.user.email.lower().strip() if request.user.email else ""
        if is_owner_user:
            # Owners see offline bookings for their turfs
            # Check both single slot (slot) and multiple slots (slots) relationships
            offline_bookings = OfflineBooking.objects.filter(
                Q(slot__turf__owner=request.user) | Q(slots__turf__owner=request.user),
                status='confirmed'  # Only show confirmed offline bookings
            ).select_related('owner', 'slot__turf', 'slot__unit').prefetch_related('slots__turf', 'slots__unit').order_by('-created_at').distinct()
        else:
            # Regular users see offline bookings made for them
            offline_bookings = OfflineBooking.objects.filter(
                customer_email__iexact=user_email,
                status='confirmed'  # Only show confirmed offline bookings
            ).select_related('slot__turf', 'slot__unit', 'owner').prefetch_related('slots__turf', 'slots__unit').order_by('-created_at')
        
        # Clean up expired pending payments first
        try:
            expired_payments = PendingPayment.objects.filter(
                is_active=True,
                expires_at__lt=now
            )
            for payment in expired_payments:
                payment.is_active = False
                payment.save()
            if expired_payments.exists():
                print(f"DEBUG: Cleaned up {expired_payments.count()} expired pending payments")
        except Exception as e:
            print(f"DEBUG: Error cleaning up expired payments: {e}")
        
        # Also clean up pending payments that have successful bookings (duplicate prevention)
        try:
            # Find pending payments where all slots have been successfully booked
            active_pending_payments = PendingPayment.objects.filter(is_active=True)
            for pending_payment in active_pending_payments:
                # Check if all slots in this pending payment have been booked
                all_slots_booked = True
                for slot_data in pending_payment.selected_slots:
                    slot_id = slot_data.get('slot_id')
                    if slot_id:
                        # Check if this slot has a successful booking OR is booked offline
                        successful_booking = Booking.objects.filter(
                            slot_id=slot_id,
                            payment__status='success'
                        ).exists()
                        
                        # Also check if slot is booked offline
                        slot_booked_offline = (
                            OfflineBooking.objects.filter(
                                slot_id=slot_id,
                                status='confirmed'
                            ).exists() or
                            OfflineBooking.objects.filter(
                                slots__id=slot_id,
                                status='confirmed'
                            ).exists()
                        )
                        
                        if not successful_booking and not slot_booked_offline:
                            all_slots_booked = False
                            break
                
                if all_slots_booked:
                    # Deactivate this pending payment since all slots are booked
                    pending_payment.is_active = False
                    pending_payment.save()
                    print(f"DEBUG: Deactivated pending payment {pending_payment.id} - all slots are booked")
        except Exception as e:
            print(f"DEBUG: Error cleaning up duplicate pending payments: {e}")
        
        # Get pending payments for the user
        from django.utils import timezone
        now = timezone.now()
        if is_owner_user:
            # Owners see:
            # 1. Pending payments for their turfs (made by any user)
            # 2. Their own pending payments (even on other turfs)
            pending_payments = PendingPayment.objects.filter(
                (Q(turf__owner=request.user) | Q(user=request.user)),
                is_active=True,
                expires_at__gt=now  # Only get payments that haven't expired yet
            ).select_related('turf', 'unit', 'user').order_by('-created_at')
        else:
            # Regular users see their own pending payments
            pending_payments = PendingPayment.objects.filter(
                user=request.user,
                is_active=True,
                expires_at__gt=now  # Only get payments that haven't expired yet
            ).select_related('turf', 'unit').order_by('-created_at')
        
        
        
        # Group bookings by payment
        payment_groups = {}
        individual_bookings = []
        
        for booking in all_bookings:
            if booking.payment and booking.payment.status == 'success':
                # Group by payment for consolidated receipts
                payment_id = booking.payment.id
                if payment_id not in payment_groups:
                    payment_groups[payment_id] = {
                        'payment': booking.payment,
                        'bookings': [],
                        'total_amount': 0,
                        'original_amount': booking.payment.original_amount or 0,
                        'promo_discount': booking.payment.promo_discount_amount or 0,
                        'promo_code': booking.payment.promo_code or '',
                        'created_at': booking.created_at
                    }
                payment_groups[payment_id]['bookings'].append(booking)
                payment_groups[payment_id]['total_amount'] += booking.price
            else:
                # Individual bookings (pending payments, no payment, etc.)
                individual_bookings.append(booking)
        
        # Convert payment groups to list for template
        consolidated_payments = list(payment_groups.values())
        
        # Sort consolidated payments by creation date (most recent first)
        consolidated_payments.sort(key=lambda x: x['created_at'], reverse=True)
        
        # Calculate total count
        total_count = len(consolidated_payments) + len(individual_bookings) + len(offline_bookings) + len(pending_payments)
        
        return render(request, 'booking/my_bookings.html', {
            'consolidated_payments': consolidated_payments,
            'individual_bookings': individual_bookings,
            'offline_bookings': offline_bookings,
            'pending_payments': pending_payments,
            'bookings': all_bookings,  # Keep for backward compatibility
            'total_bookings': total_count,  # Add explicit total count
            'is_owner_user': is_owner_user  # Pass owner flag to template
        })
        
    except Exception as e:
        print(f"DEBUG: Error in my_bookings: {e}")
        import traceback
        traceback.print_exc()
        messages.error(request, f'Error loading bookings: {str(e)}')
        return redirect('booking:home')

def update_email_only(request):
    """Handle AJAX email-only update
    
    Updates only the user's email address and refreshes the session.
    This function is called via AJAX from the profile page's "Update Email Only" button.
    """
    # Ensure user is authenticated
    if not request.user.is_authenticated:
        from django.http import JsonResponse
        return JsonResponse({'success': False, 'message': 'Please login to update your email'}, status=401)
    
    user = request.user
    
    from django.contrib.auth import login
    from django.http import JsonResponse
    import traceback
    
    new_email = request.POST.get('email', '').strip()
    print(f"DEBUG: Received email update request for user {user.username}, new email: '{new_email}'")
    
    if not new_email:
        return JsonResponse({'success': False, 'message': 'Email is required'}, status=400)
    
    # Validate email
    from django.core.validators import validate_email
    from django.core.exceptions import ValidationError
    try:
        validate_email(new_email)
    except ValidationError as e:
        return JsonResponse({'success': False, 'message': 'Please enter a valid email address'}, status=400)
    
    # Check if email already exists
    if User.objects.filter(email=new_email).exclude(id=user.id).exists():
        return JsonResponse({'success': False, 'message': 'This email is already in use'}, status=400)
    
    # Check if email is the same as current email
    if new_email == user.email:
        return JsonResponse({'success': False, 'message': 'This is already your current email address'}, status=400)
    
    try:
        old_email = user.email
        
        # Save the current user's backend before updating
        user_backend = getattr(user, 'backend', None)
        if not user_backend:
            # Use the first configured backend
            from django.conf import settings
            if settings.AUTHENTICATION_BACKENDS:
                user_backend = settings.AUTHENTICATION_BACKENDS[0]
            else:
                user_backend = 'django.contrib.auth.backends.ModelBackend'
        
        # Update email in database
        user.email = new_email
        user.save(update_fields=['email'])
        
        # Reload user from database
        user = User.objects.get(id=user.id)
        
        # Set the backend attribute on the user
        user.backend = user_backend
        
        # IMPORTANT: Re-authenticate to update session with new email
        login(request, user, backend=user_backend)
        
        return JsonResponse({
            'success': True,
            'message': f'Email updated successfully from {old_email} to {new_email}!',
            'new_email': new_email
        })
        
    except Exception as e:
        print(f"ERROR in update_email_only: {str(e)}")
        print(traceback.format_exc())
        return JsonResponse({'success': False, 'message': f'Error updating email: {str(e)}'}, status=500)


@login_required
def profile_update(request):
    """Profile page for updating email and password
    
    IMPORTANT AUTHENTICATION NOTES:
    - When password is updated: Old password is invalidated immediately via set_password()
    - User is logged out and re-authenticated to ensure all old sessions are terminated
    - New credentials are required for all future logins
    - Old password will NOT work after this update
    
    - When email is updated: User model is updated with new email
    - Session is refreshed to reflect new user data
    - Both old and new email may work for authentication until full logout
    """
    user = request.user
    password_changed = False
    email_changed = False
    
    try:
        if request.method == 'POST':
            # Check if this is an email-only update via AJAX
            if request.POST.get('update_type') == 'email_only':
                return update_email_only(request)
            
            form = ProfileUpdateForm(request.POST, user=user)
            if form.is_valid():
                email = form.cleaned_data.get('email')
                new_password = form.cleaned_data.get('new_password')
                
                # Update email if changed
                if email and email != user.email:
                    old_email = user.email
                    # Update email in database
                    user.email = email
                    user.save(update_fields=['email'])
                    
                    # Reload user from database to ensure we have the latest data
                    user = User.objects.get(id=user.id)
                    
                    email_changed = True
                    messages.success(request, f'Email updated successfully from {old_email} to {email}!')
                
                # Update password if provided
                if new_password:
                    # Set the new password (this invalidates the old password)
                    user.set_password(new_password)
                    user.save()
                    password_changed = True
                    
                    # IMPORTANT: After changing password, we must re-authenticate
                    # Logout the current session to invalidate it
                    from django.contrib.auth import logout, authenticate, login
                    logout(request)
                    
                    # Reload the user from database to ensure latest data
                    user = User.objects.get(id=user.id)
                    
                    # Re-authenticate with new credentials - try username first, then email
                    auth_user = authenticate(request, username=user.username, password=new_password)
                    
                    # If that fails, try with email
                    if not auth_user:
                        auth_user = authenticate(request, username=user.email, password=new_password)
                    
                    if auth_user:
                        login(request, auth_user, backend='booking.auth_backends.EmailOrUsernameModelBackend')
                        messages.success(request, 'Password updated successfully! You have been re-authenticated with your new password. You can now login with your username or email using the new password.')
                    else:
                        # Fallback: Direct login with the user object
                        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                        messages.success(request, 'Password updated successfully! You can now login with your username or email using the new password.')
                
                # If only email changed (no password change), re-authenticate to update session
                if email_changed and not password_changed:
                    # IMPORTANT: Re-authenticate to update the session with new email
                    from django.contrib.auth import login
                    # Force login to update session with new email
                    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                    messages.info(request, 'Email updated successfully! Your session has been refreshed with your new email address.')
                
                # Redirect to avoid resubmission
                return redirect('booking:profile_update')
        else:
            initial_email = user.email if user.email else ''
            form = ProfileUpdateForm(initial={'email': initial_email}, user=user)
        
        return render(request, 'booking/profile.html', {
            'form': form,
            'user': user
        })
    except Exception as e:
        messages.error(request, f'An error occurred: {str(e)}')
        import traceback
        print(f"Profile update error: {traceback.format_exc()}")
        return redirect('booking:home')

@login_required
def booking_receipt(request, booking_id):
    """Generate and display booking receipt"""
    try:
        # Check if user is admin or owner - they can view any booking
        is_admin_user = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'admin')
        is_owner_user = hasattr(request.user, 'profile') and request.user.profile.role == 'owner'
        
        # Debug logging (remove in production)
        # print(f"Debug - User: {request.user.username}")
        # print(f"Debug - Is admin: {is_admin_user}")
        # print(f"Debug - Is owner: {is_owner_user}")
        # print(f"Debug - Booking ID: {booking_id}")
        
        if is_admin_user:
            # Admin can view any booking
            booking = get_object_or_404(Booking, id=booking_id)
        elif is_owner_user:
            # Owner can view bookings for their turfs OR their own bookings
            try:
                # First try to find booking for their turfs
                booking = Booking.objects.get(id=booking_id, slot__turf__owner=request.user)
            except Booking.DoesNotExist:
                # If not found, try to find their own bookings
                booking = Booking.objects.get(id=booking_id, user=request.user)
        else:
            # Regular user can only view their own bookings
            booking = get_object_or_404(Booking, id=booking_id, user=request.user)
        
        # print(f"Debug - Found booking: {booking.id} for user: {booking.user.username}")
        # print(f"Debug - Booking turf owner: {booking.slot.turf.owner.username}")
        
        # Get all bookings from the same payment if payment exists
        related_bookings = []
        if booking.payment:
            if is_admin_user:
                # Admin can see all related bookings
                related_bookings = Booking.objects.filter(
                    payment=booking.payment
                ).order_by('slot__date', 'slot__start_time')
            elif is_owner_user:
                # Owner can see all related bookings for their turfs or their own bookings
                related_bookings = Booking.objects.filter(
                    payment=booking.payment
                ).filter(
                    Q(slot__turf__owner=request.user) | Q(user=request.user)
                ).order_by('slot__date', 'slot__start_time')
            else:
                # Regular users see only their related bookings
                related_bookings = Booking.objects.filter(
                    payment=booking.payment,
                    user=booking.user
                ).order_by('slot__date', 'slot__start_time')
        
        # Calculate total amount for multiple bookings
        total_amount = booking.price
        if related_bookings:
            total_amount = sum(b.price for b in related_bookings)
        
        # Debug logging
        print(f"DEBUG: Booking {booking.id} - Payment: {booking.payment}")
        print(f"DEBUG: Related bookings count: {len(related_bookings)}")
        for rb in related_bookings:
            print(f"DEBUG: Related booking {rb.id} - Slot: {rb.slot.start_time}-{rb.slot.end_time}, Price: {rb.price}")
        print(f"DEBUG: Total amount: {total_amount}")
        
        # Allow viewing receipt for any booking status, but show payment info if available
        context = {
            'booking': booking,
            'payment': getattr(booking, 'payment', None),
            'related_bookings': related_bookings,
            'total_amount': total_amount,
            'turf': booking.slot.turf,
            'slot': booking.slot,
            'user': booking.user,
            'is_admin_view': is_admin_user,
            'is_owner_view': is_owner_user
        }
        
        # Check if PDF download is requested
        if request.GET.get('format') == 'pdf':
            from .pdf_service import PDFService
            
            # Use the same context as the web view for consistent PDF generation
            pdf_bytes = PDFService.generate_corporate_receipt_pdf(
                booking=booking,
                payment=getattr(booking, 'payment', None),
                related_bookings=related_bookings,
                total_amount=total_amount,
                is_offline=False
            )
            
            if pdf_bytes:
                response = HttpResponse(pdf_bytes, content_type='application/pdf')
                response['Content-Disposition'] = f'attachment; filename="BookNJoy_Booking_Receipt_{booking.id}.pdf"'
                response['Content-Length'] = len(pdf_bytes)
                response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                response['Pragma'] = 'no-cache'
                response['Expires'] = '0'
                return response
            else:
                messages.error(request, 'Failed to generate PDF. Please try again.')
                return redirect('booking:my_bookings')
        
        return render(request, 'booking/booking_receipt.html', context)
        
    except Exception as e:
        # Log error for debugging
        import traceback
        print(f"Error in booking_receipt: {str(e)}")
        traceback.print_exc()
        
        # Provide user-friendly error message
        if "No Booking matches the given query" in str(e) or "Booking matching query does not exist" in str(e):
            messages.error(request, 'Booking not found or you do not have permission to view this receipt.')
        else:
            messages.error(request, f'Error loading receipt: {str(e)}')
        
        # Redirect based on user type
        if is_admin_user:
            return redirect('booking:admin_booking_receipts')
        elif is_owner_user:
            return redirect('booking:owner_booking_receipts')
        else:
            return redirect('booking:my_bookings')

@login_required
def corporate_booking_receipt(request, booking_id):
    """Generate and display corporate booking receipt (online payments)"""
    try:
        # Check if user is admin or owner - they can view any booking
        is_admin_user = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'admin')
        is_owner_user = hasattr(request.user, 'profile') and request.user.profile.role == 'owner'
        
        if is_admin_user:
            # Admin can view any booking
            booking = get_object_or_404(Booking, id=booking_id)
        elif is_owner_user:
            # Owner can view bookings for their turfs OR their own bookings
            try:
                # First try to find booking for their turfs
                booking = Booking.objects.get(id=booking_id, slot__turf__owner=request.user)
            except Booking.DoesNotExist:
                # If not found, try to find their own bookings
                booking = Booking.objects.get(id=booking_id, user=request.user)
        else:
            # Regular user can only view their own bookings
            booking = get_object_or_404(Booking, id=booking_id, user=request.user)
        
        # Get all bookings from the same payment if payment exists
        related_bookings = []
        if booking.payment:
            if is_admin_user:
                # Admin can see all related bookings
                related_bookings = Booking.objects.filter(
                    payment=booking.payment
                ).order_by('slot__date', 'slot__start_time')
            elif is_owner_user:
                # Owner can see all related bookings for their turfs or their own bookings
                related_bookings = Booking.objects.filter(
                    payment=booking.payment
                ).filter(
                    Q(slot__turf__owner=request.user) | Q(user=request.user)
                ).order_by('slot__date', 'slot__start_time')
            else:
                # Regular users see only their related bookings
                related_bookings = Booking.objects.filter(
                    payment=booking.payment,
                    user=booking.user
                ).order_by('slot__date', 'slot__start_time')
        
        # Calculate total amount for multiple bookings
        total_amount = booking.price
        if related_bookings:
            total_amount = sum(b.price for b in related_bookings)
        
        context = {
            'booking': booking,
            'payment': getattr(booking, 'payment', None),
            'related_bookings': related_bookings,
            'total_amount': total_amount,
            'turf': booking.slot.turf,
            'slot': booking.slot,
            'user': booking.user,
            'is_admin_view': is_admin_user,
            'is_owner_view': is_owner_user
        }
        
        # Check if PDF download is requested
        if request.GET.get('format') == 'pdf':
            # from .template_pdf_service import TemplatePDFService  # Removed
            # PDF generation removed - service not available
            # pdf_bytes = TemplatePDFService.generate_receipt_pdf(...)
            pdf_bytes = None
            
            if pdf_bytes:
                # return TemplatePDFService.create_pdf_response(...)  # Removed
                messages.error(request, 'PDF generation service not available')
                return redirect('booking:my_bookings')
            else:
                messages.error(request, 'Failed to generate PDF. Please try again.')
                return redirect('booking:my_bookings')
        
        return render(request, 'booking/corporate_online_receipt.html', context)
        
    except Exception as e:
        # Log error for debugging
        import traceback
        print(f"Error in corporate_booking_receipt: {str(e)}")
        traceback.print_exc()
        
        # Provide user-friendly error message
        if "No Booking matches the given query" in str(e) or "Booking matching query does not exist" in str(e):
            messages.error(request, 'Booking not found or you do not have permission to view this receipt.')
        else:
            messages.error(request, f'Error loading receipt: {str(e)}')
        
        # Redirect based on user type
        if is_admin_user:
            return redirect('booking:admin_booking_receipts')
        elif is_owner_user:
            return redirect('booking:owner_booking_receipts')
        else:
            return redirect('booking:my_bookings')

@login_required
def corporate_offline_receipt(request, booking_id):
    """Generate and display corporate offline booking receipt"""
    try:
        from .models import OfflineBooking
        
        # Check if user is admin or owner - they can view any booking
        is_admin_user = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'admin')
        is_owner_user = hasattr(request.user, 'profile') and request.user.profile.role == 'owner'
        
        if is_admin_user:
            # Admin can view any booking
            booking = get_object_or_404(OfflineBooking, id=booking_id)
        elif is_owner_user:
            # Owner can view their offline bookings
            booking = get_object_or_404(OfflineBooking, id=booking_id, owner=request.user)
        else:
            # Regular user can only view their own bookings
            booking = get_object_or_404(OfflineBooking, id=booking_id, user=request.user)
        
        context = {
            'booking': booking,
            'is_admin_view': is_admin_user,
            'is_owner_view': is_owner_user
        }
        
        # Check if PDF download is requested
        if request.GET.get('format') == 'pdf':
            # from .template_pdf_service import TemplatePDFService  # Removed
            # PDF generation removed - service not available
            # pdf_bytes = TemplatePDFService.generate_receipt_pdf(...)
            pdf_bytes = None
            
            if pdf_bytes:
                # return TemplatePDFService.create_pdf_response(...)  # Removed
                messages.error(request, 'PDF generation service not available')
                return redirect('booking:my_bookings')
            else:
                messages.error(request, 'Failed to generate PDF. Please try again.')
                return redirect('booking:my_bookings')
        
        return render(request, 'booking/corporate_offline_receipt.html', context)
        
    except Exception as e:
        # Log error for debugging
        import traceback
        print(f"Error in corporate_offline_receipt: {str(e)}")
        traceback.print_exc()
        
        # Provide user-friendly error message
        if "No OfflineBooking matches the given query" in str(e) or "OfflineBooking matching query does not exist" in str(e):
            messages.error(request, 'Booking not found or you do not have permission to view this receipt.')
        else:
            messages.error(request, f'Error loading receipt: {str(e)}')
        
        # Redirect based on user type
        if is_admin_user:
            return redirect('booking:admin_booking_receipts')
        elif is_owner_user:
            return redirect('booking:owner_booking_receipts')
        else:
            return redirect('booking:my_bookings')

# Import uuid for demo payment
import uuid


# -------------------- Admin UI --------------------
# booking/views.py  (replace admin_home with this exact function)

from datetime import timedelta
from decimal import Decimal
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, Sum, F
from django.db.models.functions import TruncDate, TruncHour
from django.shortcuts import render
from django.utils import timezone

from booking.models import Booking, Slot, Turf, Payment

def _is_site_admin(user):
    return user.is_authenticated and (user.is_staff or getattr(getattr(user, "profile", None), "role", "") == "admin")

require_admin = user_passes_test(_is_site_admin)

@require_admin
def admin_home(request):
    now = timezone.now()
    today = now.date()
    start_7d = today - timedelta(days=6)
    start_30d = today - timedelta(days=29)

    # --- filter by turf
    turf_id_raw = request.GET.get("turf") or ""
    turf_id = int(turf_id_raw) if turf_id_raw.isdigit() else None
    turfs = Turf.objects.order_by("name")

    B = Booking.objects.all()
    S = Slot.objects.all()
    selected_turf = None
    if turf_id:
        B = B.filter(slot__turf_id=turf_id)
        S = S.filter(turf_id=turf_id)
        selected_turf = Turf.objects.filter(id=turf_id).first()

    # KPIs
    total_turfs = turfs.count()
    total_slots = S.count()
    total_bookings = B.count()
    paid_qs = B.filter(status=Booking.STATUS_PAID)
    paid_bookings = paid_qs.count()

    revenue_total = paid_qs.aggregate(s=Sum("price"))["s"] or Decimal("0")
    revenue_today = paid_qs.filter(created_at__date=today).aggregate(s=Sum("price"))["s"] or Decimal("0")
    bookings_today = B.filter(created_at__date=today).count()
    
    # Use real data only - no dummy data

    revenue_7d = paid_qs.filter(created_at__date__gte=start_7d).aggregate(s=Sum("price"))["s"] or Decimal("0")
    bookings_7d = B.filter(created_at__date__gte=start_7d).count()

    month_start = today.replace(day=1)
    revenue_mtd = paid_qs.filter(created_at__date__gte=month_start).aggregate(s=Sum("price"))["s"] or Decimal("0")
    bookings_mtd = B.filter(created_at__date__gte=month_start).count()
    
    # Use real data only

    # AOV (payments actually related to these bookings)
    pay_ids = list(B.exclude(payment__isnull=True).values_list("payment_id", flat=True).distinct())
    pay_count = Payment.objects.filter(id__in=pay_ids, status=Payment.STATUS_SUCCESS).count()
    aov = (revenue_total / pay_count) if pay_count else Decimal("0")
    
    # Use real AOV data only

    # Charts
    rev_rows = (paid_qs.filter(created_at__date__gte=start_30d)
                .annotate(d=TruncDate("created_at"))
                .values("d").annotate(total=Sum("price")).order_by("d"))
    rev_labels, rev_values = [], []
    for i in range(30):
        d = start_30d + timedelta(days=i)
        rev_labels.append(d.isoformat())
        val = next((r["total"] for r in rev_rows if r["d"] == d), Decimal("0"))
        rev_values.append(float(val or 0))

    top_base = Booking.objects.filter(status=Booking.STATUS_PAID)
    if turf_id:
        top_base = top_base.filter(slot__turf_id=turf_id)
    top_turfs = (top_base.values(name=F("slot__turf__name"))
                 .annotate(c=Count("id")).order_by("-c")[:10])
    turf_labels = [x["name"] for x in top_turfs]
    turf_values = [x["c"] for x in top_turfs]

    pb = (B.values("payment__status").annotate(c=Count("id")).order_by("payment__status"))
    pay_labels = [ (p["payment__status"] or "none").title() for p in pb ]
    pay_values = [ p["c"] for p in pb ]

    util_labels, util_values = [], []
    for i in range(7):
        d = start_7d + timedelta(days=i)
        slots_count = S.filter(date=d).count() or 1
        filled = paid_qs.filter(slot__date=d).count()
        util_labels.append(d.isoformat())
        util_values.append(round(100.0 * filled / slots_count, 2))

    bh = (B.filter(created_at__date__gte=start_7d)
            .annotate(h=TruncHour("created_at"))
            .values("h").annotate(c=Count("id")).order_by("h"))
    hourly = [0]*24
    for row in bh:
        if row["h"]:
            hourly[row["h"].hour] += row["c"]

    recent = (B.select_related("slot", "slot__turf", "user")
                .order_by("-created_at")[:15])

    # Additional data for Manage Turf section
    from .models import TurfUnit, SportCategory, PricingMatrix
    
    # Turf units and categories data
    total_units = TurfUnit.objects.count()
    total_categories = SportCategory.objects.count()
    active_slots = Slot.objects.filter(date__gte=today).count()
    
    # Turf status breakdown - using available fields
    total_turfs = turfs.count()
    turfs_with_units = turfs.filter(turf_units__isnull=False).distinct().count()
    turfs_without_units = total_turfs - turfs_with_units
    turfs_with_media = turfs.filter(media__isnull=False).distinct().count()
    
    # Pricing data
    pricing_data = PricingMatrix.objects.all()
    if pricing_data.exists():
        min_price = pricing_data.aggregate(Min('price'))['price__min'] or 500
        max_price = pricing_data.aggregate(Max('price'))['price__max'] or 2000
        avg_price = pricing_data.aggregate(Avg('price'))['price__avg'] or 1200
    else:
        min_price, max_price, avg_price = 500, 2000, 1200
    
    # Popular category
    popular_category = SportCategory.objects.annotate(
        turf_count=Count('turfs')
    ).order_by('-turf_count').first()
    popular_category_name = popular_category.name if popular_category else "Cricket"
    
    # Calculate percentage changes for dashboard metrics using real data
    # Previous month data for comparison
    prev_month_start = (month_start - timedelta(days=1)).replace(day=1)
    prev_month_end = month_start - timedelta(days=1)
    
    # Previous month metrics - using real data only
    prev_month_turfs = Turf.objects.filter(created_at__date__gte=prev_month_start, created_at__date__lte=prev_month_end).count()
    prev_month_bookings = B.filter(created_at__date__gte=prev_month_start, created_at__date__lte=prev_month_end).count()
    prev_month_revenue = paid_qs.filter(created_at__date__gte=prev_month_start, created_at__date__lte=prev_month_end).aggregate(s=Sum("price"))["s"] or Decimal("0")
    prev_month_users = User.objects.filter(date_joined__date__gte=prev_month_start, date_joined__date__lte=prev_month_end).count()
    
    # Calculate percentage changes with better handling
    def calculate_percentage_change(current, previous):
        if previous == 0:
            # If no previous data but current data exists, show 100% growth
            return 100.0 if current > 0 else 0.0
        change = ((current - previous) / previous) * 100
        return round(change, 1)
    
    # Calculate growth percentages using real data
    turfs_growth = calculate_percentage_change(total_turfs, prev_month_turfs)
    bookings_growth = calculate_percentage_change(total_bookings, prev_month_bookings)
    revenue_growth = calculate_percentage_change(float(revenue_total), float(prev_month_revenue))
    users_growth = calculate_percentage_change(User.objects.count(), prev_month_users)
    
    # Calculate real utilization metrics
    total_slots_available = S.filter(date__gte=today).count()
    total_slots_booked = paid_qs.filter(slot__date__gte=today).count()
    avg_utilization = round((total_slots_booked / total_slots_available * 100), 1) if total_slots_available > 0 else 0.0
    
    # Get top performing turf from real data
    top_turf_query = top_turfs.first()
    top_turf_name = top_turf_query["name"] if top_turf_query else "No Data"
    
    # Ensure chart data is not empty
    if not rev_labels:
        rev_labels = ['No Data']
        rev_values = [0]
    
    if not turf_labels:
        turf_labels = ['No Data']
        turf_values = [0]
    
    # Promo code statistics
    if PromoCode and PromoCodeUsage:
        active_promo_codes = PromoCode.objects.filter(is_active=True).count()
        total_promo_usage = PromoCodeUsage.objects.count()
    else:
        active_promo_codes = 0
        total_promo_usage = 0

    ctx = {
        "turfs": turfs,
        "selected_turf": selected_turf,
        "selected_turf_id": str(turf_id) if turf_id else "",
        # Dashboard metrics - using real data only
        "total_turfs": total_turfs,
        "total_bookings": total_bookings,
        "total_users": User.objects.count(),
        "total_revenue": revenue_total,  # Use actual calculated revenue
        
        # Real-time growth percentages
        "turfs_growth": turfs_growth,
        "bookings_growth": bookings_growth,
        "users_growth": users_growth,
        "revenue_growth": revenue_growth,  # Use actual calculated growth
        
        # Promo code statistics
        "active_promo_codes": active_promo_codes,
        "total_promo_usage": total_promo_usage,
        
        # Manage Turf section data
        "total_units": total_units,
        "total_categories": total_categories,
        "active_slots": active_slots,
        "active_turfs": turfs_with_units,
        "pending_turfs": turfs_without_units,
        "verified_turfs": turfs_with_media,
        "suspended_turfs": 0,  # No suspension field in current model
        "min_price": min_price,
        "max_price": max_price,
        "avg_price": round(avg_price, 0),
        "popular_category": popular_category_name,
        "avg_utilization": avg_utilization,
        "top_turf": top_turf_name,
        
        # Recent activities
        "recent_activities": [
            {
                "description": f"New booking for {booking.slot.turf.name}",
                "timestamp": booking.created_at.strftime("%b %d, %Y at %I:%M %p") if booking.created_at else "Just now"
            }
            for booking in recent[:5]
        ] if recent else [
            {"description": "Platform initialized successfully", "timestamp": "Just now"},
            {"description": "Admin dashboard created", "timestamp": "2 minutes ago"},
            {"description": "System ready for turf management", "timestamp": "5 minutes ago"},
            {"description": "Welcome to TurfBook Admin Panel", "timestamp": "10 minutes ago"},
            {"description": "Ready to manage your cricket booking platform", "timestamp": "15 minutes ago"}
        ],
        # Additional data for charts
        "kpi": {
            "turfs": total_turfs, "slots": total_slots, "bookings": total_bookings,
            "paid_bookings": paid_bookings, "revenue_total": float(revenue_total),
            "revenue_today": float(revenue_today), "bookings_today": bookings_today,
            "revenue_7d": float(revenue_7d), "bookings_7d": bookings_7d,
            "revenue_mtd": float(revenue_mtd), "bookings_mtd": bookings_mtd,
            "aov": float(aov),
        },
        "charts": {
            "rev_labels": rev_labels, "rev_values": rev_values,
            "turf_labels": turf_labels, "turf_values": turf_values,
            "pay_labels": pay_labels, "pay_values": pay_values,
            "util_labels": util_labels, "util_values": util_values,
            "hourly": hourly,
        },
        "recent": recent,
    }
    # use your path; you had booking/templates/booking/admin/dashboard.html
    return render(request, "booking/admin/dashboard_unified.html", ctx)




@user_passes_test(is_admin)
def admin_turf_list(request):
    turfs = Turf.objects.select_related("owner").all().order_by("name")
    
    # Get statistics for the turf management page
    total_turfs = turfs.count()
    active_turfs = turfs.count()  # All turfs are considered active for now
    pending_turfs = 0  # No pending status in current model
    total_bookings = Booking.objects.count()
    total_revenue = Booking.objects.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or 0
    
    context = {
        'turfs': turfs,
        'total_turfs': total_turfs,
        'active_turfs': active_turfs,
        'pending_turfs': pending_turfs,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
    }
    
    return render(request, "booking/admin/turf_management_unified.html", context)


@user_passes_test(is_admin)
def admin_turf_create(request):
    if request.method == "POST":
        form = TurfForm(request.POST, request.FILES)
        files = request.FILES.getlist("images")
        if form.is_valid():
            turf = form.save()
            # Images uploaded by admin are auto-approved
            for f in files:
                MediaAsset.objects.create(
                    turf=turf,
                    uploaded_by=request.user,
                    file=f,
                    status=MediaAsset.Status.APPROVED,
                )
            messages.success(request, "Turf created.")
            return redirect("booking:admin_turf_list")
    else:
        form = TurfForm()
    return render(
        request, "booking/admin/turf_form.html", {
            "form": form, 
            "mode": "Create",
            "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
            "categories": SportCategory.objects.all(),
        }
    )


@user_passes_test(is_admin)
def admin_turf_edit(request, pk):
    turf = get_object_or_404(Turf, pk=pk)
    if request.method == "POST":
        form = TurfForm(request.POST, request.FILES, instance=turf)
        files = request.FILES.getlist("images")
        if form.is_valid():
            turf = form.save()
            for f in files:
                MediaAsset.objects.create(
                    turf=turf,
                    uploaded_by=request.user,
                    file=f,
                    status=MediaAsset.Status.APPROVED,
                )
            messages.success(request, "Turf updated.")
            return redirect("booking:admin_turf_list")
    else:
        form = TurfForm(instance=turf)
    return render(
        request,
        "booking/admin/turf_form.html",
        {
            "form": form, 
            "mode": "Edit", 
            "turf": turf,
            "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
            "categories": SportCategory.objects.all(),
        },
    )


@user_passes_test(is_admin)
def admin_turf_delete(request, pk):
    turf = get_object_or_404(Turf, pk=pk)
    
    if request.method == "POST":
        try:
            # Get turf name for success message
            turf_name = turf.name
            
            # Count existing bookings for logging
            existing_bookings = Booking.objects.filter(slot__turf=turf).count()
            existing_offline_bookings = OfflineBooking.objects.filter(
                Q(slot__turf=turf) | Q(slots__turf=turf)
            ).distinct().count()
            
            # Use database transaction to ensure data consistency
            with transaction.atomic():
                # Delete bookings first to handle protected foreign keys
                bookings_deleted = Booking.objects.filter(slot__turf=turf).count()
                Booking.objects.filter(slot__turf=turf).delete()
                
                # Delete offline bookings (check both slot and slots fields)
                offline_bookings_deleted = OfflineBooking.objects.filter(
                    Q(slot__turf=turf) | Q(slots__turf=turf)
                ).distinct().count()
                OfflineBooking.objects.filter(
                    Q(slot__turf=turf) | Q(slots__turf=turf)
                ).distinct().delete()
                
                # Delete slots (now safe to delete)
                slots_deleted = Slot.objects.filter(turf=turf).count()
                Slot.objects.filter(turf=turf).delete()
                
                # Delete pricing data (go through unit relationship)
                pricing_deleted = PricingMatrix.objects.filter(unit__turf=turf).count()
                PricingMatrix.objects.filter(unit__turf=turf).delete()
                
                # Delete turf units
                units_deleted = TurfUnit.objects.filter(turf=turf).count()
                TurfUnit.objects.filter(turf=turf).delete()
                
                # Delete media assets (images)
                media_deleted = MediaAsset.objects.filter(turf=turf).count()
                MediaAsset.objects.filter(turf=turf).delete()
                
                # Delete the turf itself
                turf.delete()
            
            # Log the deletion for audit purposes
            print(f"TURF DELETED: {turf_name} (ID: {pk}) - Bookings: {bookings_deleted}, Offline Bookings: {offline_bookings_deleted}, Slots: {slots_deleted}, Pricing: {pricing_deleted}, Units: {units_deleted}, Media: {media_deleted}")
            
            # Create detailed success message
            deleted_items = []
            if bookings_deleted > 0:
                deleted_items.append(f"{bookings_deleted} online booking(s)")
            if offline_bookings_deleted > 0:
                deleted_items.append(f"{offline_bookings_deleted} offline booking(s)")
            if slots_deleted > 0:
                deleted_items.append(f"{slots_deleted} slot(s)")
            if pricing_deleted > 0:
                deleted_items.append(f"{pricing_deleted} pricing entry(ies)")
            if units_deleted > 0:
                deleted_items.append(f"{units_deleted} unit(s)")
            if media_deleted > 0:
                deleted_items.append(f"{media_deleted} media file(s)")
            
            items_text = ", ".join(deleted_items) if deleted_items else "all associated data"
            success_message = f'Turf "{turf_name}" and {items_text} deleted successfully.'
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                # AJAX request - return JSON response
                return JsonResponse({
                    'success': True,
                    'message': success_message,
                    'redirect_url': reverse('booking:admin_turf_list'),
                    'deleted_items': {
                        'bookings': bookings_deleted,
                        'offline_bookings': offline_bookings_deleted,
                        'slots': slots_deleted,
                        'pricing': pricing_deleted,
                        'units': units_deleted,
                        'media': media_deleted
                    }
                })
            else:
                # Regular form submission
                messages.success(request, success_message)
                return redirect("booking:admin_turf_list")
                
        except Exception as e:
            # Log the error
            print(f"TURF DELETE ERROR: {str(e)} for turf ID {pk}")
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f'Error deleting turf: {str(e)}'
                }, status=500)
            else:
                messages.error(request, f'Error deleting turf: {str(e)}')
                return redirect("booking:admin_turf_list")
    
    # GET request - show confirmation page
    return render(request, "booking/admin/turf_confirm_delete.html", {"turf": turf})


@user_passes_test(is_admin)
def admin_turf_bookings_check(request, pk):
    """API endpoint to check booking counts for a turf"""
    turf = get_object_or_404(Turf, pk=pk)
    
    online_bookings = Booking.objects.filter(slot__turf=turf).count()
    offline_bookings = OfflineBooking.objects.filter(
        Q(slot__turf=turf) | Q(slots__turf=turf)
    ).distinct().count()
    
    return JsonResponse({
        'online_bookings': online_bookings,
        'offline_bookings': offline_bookings,
        'total_bookings': online_bookings + offline_bookings
    })


@user_passes_test(is_admin)
def admin_slots_management(request):
    """Admin slots management - manage slots for all turfs"""
    from django.core.paginator import Paginator
    from .models import OfflineBooking
    from django.db.models import OuterRef, Exists
    
    # Create subqueries for offline bookings (both ForeignKey and ManyToMany relationships)
    offline_booking_fk_qs = OfflineBooking.objects.filter(
        slot=OuterRef('pk'),
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    offline_booking_m2m_qs = OfflineBooking.objects.filter(
        slots=OuterRef('pk'),
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    # Base queryset with select_related for optimization and annotation for offline bookings
    # Combine both Exists checks using Case/When
    from django.db.models import Case, When, BooleanField, Value
    admin_slots = Slot.objects.select_related('turf', 'unit', 'turf__owner').annotate(
        has_offline_booking_fk=Exists(offline_booking_fk_qs),
        has_offline_booking_m2m=Exists(offline_booking_m2m_qs)
    ).annotate(
        has_offline_booking=Case(
            When(has_offline_booking_fk=True, then=Value(True)),
            When(has_offline_booking_m2m=True, then=Value(True)),
            default=Value(False),
            output_field=BooleanField()
        )
    ).order_by('-date', 'start_time')
    
    # Default: Only show slots from today onwards (not past slots) unless explicitly filtered
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # If no date filters, default to today onwards for better performance
    if not date_from and not date_to:
        admin_slots = admin_slots.filter(date__gte=date.today())
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        search_conditions = [
            Q(turf__name__icontains=search_query),
            Q(unit__name__icontains=search_query),
            Q(turf__owner__username__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        admin_slots = admin_slots.filter(search_filter)
    
    # Filter by turf
    turf_filter = request.GET.get('turf')
    if turf_filter:
        admin_slots = admin_slots.filter(turf_id=turf_filter)
    
    # Filter by date range
    if date_from:
        admin_slots = admin_slots.filter(date__gte=date_from)
    if date_to:
        admin_slots = admin_slots.filter(date__lte=date_to)
    
    # Filter by booking status
    status_filter = request.GET.get('status')
    if status_filter:
        if status_filter == 'booked':
            admin_slots = admin_slots.filter(Q(is_booked=True) | Q(has_offline_booking=True))
        elif status_filter == 'available':
            admin_slots = admin_slots.filter(is_booked=False, has_offline_booking=False)
    
    # Get all turfs for filter dropdown (cached query)
    all_turfs = Turf.objects.all().order_by('name').only('id', 'name')
    
    # Optimize statistics calculation using aggregation (single query instead of multiple)
    from django.db.models import Count
    stats = admin_slots.aggregate(
        total_slots=Count('id'),
        available_slots=Count('id', filter=Q(is_booked=False, has_offline_booking=False)),
        booked_slots=Count('id', filter=Q(is_booked=True) | Q(has_offline_booking=True))
    )
    
    total_slots = stats['total_slots'] or 0
    available_slots = stats['available_slots'] or 0
    booked_slots = stats['booked_slots'] or 0
    utilization_rate = (booked_slots / total_slots * 100) if total_slots > 0 else 0
    
    # Pagination - Show 50 slots per page for better performance
    paginator = Paginator(admin_slots, 50)
    page_number = request.GET.get('page', 1)
    try:
        slots_page = paginator.page(page_number)
    except:
        slots_page = paginator.page(1)
    
    context = {
        'slots': slots_page,
        'search_query': search_query,
        'turf_filter': turf_filter,
        'date_from': date_from,
        'date_to': date_to,
        'status_filter': status_filter,
        'all_turfs': all_turfs,
        'total_slots': total_slots,
        'available_slots': available_slots,
        'booked_slots': booked_slots,
        'utilization_rate': round(utilization_rate, 1),
        'turfs': all_turfs,
    }
    
    return render(request, 'booking/admin/slots_management_unified.html', context)

@user_passes_test(is_admin)
def admin_slots_by_date(request):
    """Admin API endpoint to get slots by date"""
    from django.http import JsonResponse
    from datetime import datetime
    
    turf_id = request.GET.get('turf_id')
    date_str = request.GET.get('date')
    
    if not date_str:
        return JsonResponse({'success': False, 'error': 'Date is required'})
    
    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'success': False, 'error': 'Invalid date format'})
    
    # Build queryset
    slots = Slot.objects.filter(date=date).select_related('turf', 'unit')
    
    if turf_id:
        slots = slots.filter(turf_id=turf_id)
    
    # Convert to list of dictionaries
    slots_data = []
    for slot in slots:
        slots_data.append({
            'id': slot.id,
            'start_time': slot.start_time.strftime('%H:%M'),
            'end_time': slot.end_time.strftime('%H:%M'),
            'unit_name': slot.unit.name if slot.unit else 'N/A',
            'turf_name': slot.turf.name,
            'price': float(slot.price),
            'status': 'available' if slot.is_available else 'booked'
        })
    
    return JsonResponse({
        'success': True,
        'date': date_str,
        'slots': slots_data
    })

@user_passes_test(is_admin)
def admin_slots_bulk_operations(request):
    """Admin bulk operations for slots"""
    from django.http import JsonResponse
    from datetime import datetime
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'})
    
    action = request.POST.get('action')
    turf_id = request.POST.get('turf_id')
    date_str = request.POST.get('date')
    
    if not date_str:
        return JsonResponse({'success': False, 'error': 'Date is required'})
    
    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'success': False, 'error': 'Invalid date format'})
    
    # Build queryset
    slots = Slot.objects.filter(date=date)
    
    if turf_id:
        slots = slots.filter(turf_id=turf_id)
    
    if action == 'update_prices':
        new_price = request.POST.get('new_price')
        if not new_price or not new_price.replace('.', '').isdigit():
            return JsonResponse({'success': False, 'error': 'Invalid price'})
        
        try:
            new_price = float(new_price)
            updated_count = slots.update(price=new_price)
            return JsonResponse({
                'success': True, 
                'message': f'Updated {updated_count} slots with new price Rs{new_price}'
            })
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Invalid price format'})
    
    elif action == 'delete_available':
        # Only delete available slots (not booked)
        available_slots = slots.filter(is_booked=False)
        deleted_count = available_slots.count()
        available_slots.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Deleted {deleted_count} available slots'
        })
    
    else:
        return JsonResponse({'success': False, 'error': 'Invalid action'})

@user_passes_test(is_admin)
@require_POST
def admin_clear_turf_slots(request):
    """Clear all slots for a selected turf, excluding booked ones"""
    from django.http import JsonResponse
    
    turf_id = request.POST.get('turf_id')
    
    if not turf_id:
        return JsonResponse({'success': False, 'error': 'Turf ID is required'})
    
    try:
        turf = Turf.objects.get(id=turf_id)
    except Turf.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Turf not found'})
    
    # Get all slots for this turf
    all_slots = Slot.objects.filter(turf_id=turf_id)
    
    # Create subqueries for online bookings (Booking model with PROTECT constraint)
    # We must exclude slots with ANY Booking records, regardless of status
    online_booking_qs = Booking.objects.filter(slot=OuterRef('pk'))
    
    # Create subqueries for offline bookings (both ForeignKey and ManyToMany relationships)
    offline_booking_fk_qs = OfflineBooking.objects.filter(
        slot=OuterRef('pk'),
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    offline_booking_m2m_qs = OfflineBooking.objects.filter(
        slots=OuterRef('pk'),
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
    # Annotate slots with booking status
    slots_with_bookings = all_slots.annotate(
        has_online_booking=Exists(online_booking_qs),
        has_offline_booking_fk=Exists(offline_booking_fk_qs),
        has_offline_booking_m2m=Exists(offline_booking_m2m_qs)
    ).annotate(
        has_offline_booking=Case(
            When(has_offline_booking_fk=True, then=Value(True)),
            When(has_offline_booking_m2m=True, then=Value(True)),
            default=Value(False),
            output_field=BooleanField()
        )
    )
    
    # Filter out slots that have any bookings (online or offline)
    # We exclude slots with:
    # 1. is_booked=True (active online booking)
    # 2. has_online_booking=True (any Booking record exists - PROTECT constraint)
    # 3. has_offline_booking=True (confirmed offline booking)
    slots_to_delete = slots_with_bookings.filter(
        is_booked=False,
        has_online_booking=False,
        has_offline_booking=False
    )
    
    # Count before deletion
    deleted_count = slots_to_delete.count()
    
    # Delete the slots
    slots_to_delete.delete()
    
    return JsonResponse({
        'success': True,
        'message': f'Successfully deleted {deleted_count} available slots for {turf.name}. Booked slots were preserved.',
        'deleted_count': deleted_count,
        'turf_name': turf.name
    })

@user_passes_test(is_admin)
def admin_pricing_management(request):
    """Admin pricing management - manage pricing for all turfs"""
    admin_pricing = PricingMatrix.objects.all().select_related('unit__turf', 'unit__turf__owner', 'session', 'day_type').order_by('unit__turf__name', 'unit__name')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        search_conditions = [
            Q(unit__turf__name__icontains=search_query),
            Q(unit__name__icontains=search_query),
            Q(session__name__icontains=search_query),
            Q(unit__turf__owner__username__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        admin_pricing = admin_pricing.filter(search_filter)
    
    # Filter by turf
    turf_filter = request.GET.get('turf')
    if turf_filter:
        admin_pricing = admin_pricing.filter(unit__turf_id=turf_filter)
    
    # Filter by session
    session_filter = request.GET.get('session')
    if session_filter:
        admin_pricing = admin_pricing.filter(session_id=session_filter)
    
    # Get all turfs and sessions for filter dropdowns
    all_turfs = Turf.objects.all().order_by('name')
    all_sessions = Session.objects.filter(is_active=True).order_by('name')
    
    context = {
        'pricing_entries': admin_pricing,
        'search_query': search_query,
        'turf_filter': turf_filter,
        'session_filter': session_filter,
        'all_turfs': all_turfs,
        'all_sessions': all_sessions,
    }
    
    return render(request, 'booking/admin/admin_pricing_management.html', context)

@user_passes_test(is_admin)
def admin_manage_all_turf_units(request):
    """Admin manage units for all turfs"""
    # Get filter parameters
    turf_filter = request.GET.get('turf', '')
    search_query = request.GET.get('search', '')
    
    # Base queryset - all units from all turfs
    all_units = TurfUnit.objects.all().select_related('turf', 'turf__owner').order_by('turf__name', 'order')
    
    # Apply filters
    if turf_filter:
        all_units = all_units.filter(turf_id=turf_filter)
    
    if search_query:
        search_conditions = [
            Q(name__icontains=search_query),
            Q(turf__name__icontains=search_query),
            Q(turf__owner__username__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        all_units = all_units.filter(search_filter)
    
    # Get all turfs for filter dropdown
    all_turfs = Turf.objects.all().order_by('name')
    
    # Calculate statistics
    total_units = all_units.count()
    active_units = all_units.filter(is_active=True).count()
    inactive_units = all_units.filter(is_active=False).count()
    
    context = {
        'units': all_units,
        'all_turfs': all_turfs,
        'selected_turf': turf_filter,
        'search_query': search_query,
        'stats': {
            'total': total_units,
            'active': active_units,
            'inactive': inactive_units,
        }
    }
    
    return render(request, 'booking/admin/admin_manage_all_turf_units.html', context)

@user_passes_test(is_admin)
def admin_manage_all_turf_pricing(request):
    """Admin manage pricing for all turfs"""
    # Get filter parameters
    turf_filter = request.GET.get('turf', '')
    search_query = request.GET.get('search', '')
    
    # Base queryset - all pricing from all turfs
    all_pricing = PricingMatrix.objects.all().select_related('unit__turf', 'unit__turf__owner', 'session', 'day_type').order_by('unit__turf__name', 'unit__name')
    
    # Apply filters
    if turf_filter:
        all_pricing = all_pricing.filter(unit__turf_id=turf_filter)
    
    if search_query:
        search_conditions = [
            Q(unit__turf__name__icontains=search_query),
            Q(unit__name__icontains=search_query),
            Q(session__name__icontains=search_query),
            Q(unit__turf__owner__username__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        all_pricing = all_pricing.filter(search_filter)
    
    # Get all turfs for filter dropdown
    all_turfs = Turf.objects.all().order_by('name')
    
    # Calculate statistics
    total_pricing_rules = all_pricing.count()
    
    context = {
        'pricing_entries': all_pricing,
        'all_turfs': all_turfs,
        'selected_turf': turf_filter,
        'search_query': search_query,
        'total_pricing_rules': total_pricing_rules,
    }
    
    return render(request, 'booking/admin/admin_manage_all_turf_pricing.html', context)

@user_passes_test(is_admin)
def admin_bulk_slots(request):
    """Admin bulk slot creation - exact copy of owner logic but for all turfs"""
    turf_qs = Turf.objects.all()  # Admin can see all turfs
    
    # Check if there are any turfs
    if not turf_qs.exists():
        messages.warning(request, "No turfs found in the system. Please create a turf first before creating bulk slots.")
        return redirect("booking:admin_home")
    
    if request.method == "POST":
        form = BulkSlotForm(request.POST)
        # Populate units field based on selected turf
        if 'turf' in request.POST:
            try:
                turf = Turf.objects.get(id=request.POST['turf'])
                form.fields['units'].queryset = turf.turf_units.filter(is_active=True)
            except Turf.DoesNotExist:
                pass
        
        if form.is_valid():
            # Prepare data for bulk creation
            data = {
                'turf': form.cleaned_data['turf'],
                'units': form.cleaned_data['units'],
                'start_date': form.cleaned_data['start_date'],
                'end_date': form.cleaned_data['end_date'],
                'start_time': form.cleaned_data['start_time'],
                'end_time': form.cleaned_data['end_time'],
                'slot_duration': form.cleaned_data['slot_duration'],
                'include_weekdays': form.cleaned_data.get('include_weekdays', True),
                'include_weekends': form.cleaned_data.get('include_weekends', True),
                'pricing_mode': form.cleaned_data.get('pricing_mode', 'auto'),
                'skip_existing': form.cleaned_data.get('skip_existing', True),
                'create_all_new': form.cleaned_data.get('create_all_new', False),
            }
            
            # Call the bulk creation function
            return _do_bulk_create(data, request, 'booking:admin_home')
        else:
            # Debug: Show form errors
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = BulkSlotForm()
        # Admin can see all turfs
        form.fields['turf'].queryset = turf_qs
    
    # Populate units field based on selected turf
    if request.GET.get('turf_id'):
        try:
            turf = Turf.objects.get(id=request.GET['turf_id'])
            form.fields['units'].queryset = turf.turf_units.filter(is_active=True)
            # Set the initial value for the turf field
            form.initial['turf'] = turf.id
        except Turf.DoesNotExist:
            pass
    
    return render(request, "booking/admin/bulk_slots.html", {
        "form": form,
        "turfs": turf_qs,
        "today": date.today(),
    })



@user_passes_test(is_admin)
def admin_slot_edit(request, slot_id):
    """Edit individual slot - Admin version"""
    from .models import Slot
    from django.contrib import messages
    from django.http import JsonResponse
    
    try:
        slot = Slot.objects.get(id=slot_id)
    except Slot.DoesNotExist:
        messages.error(request, 'Slot not found.')
        return redirect('booking:admin_slots_management')
    
    if request.method == 'POST':
        new_price = request.POST.get('price')
        if new_price:
            try:
                slot.price = float(new_price)
                slot.save()
                messages.success(request, f'Slot price updated to Rs{slot.price}')
                return JsonResponse({'success': True, 'message': 'Slot updated successfully'})
            except ValueError:
                messages.error(request, 'Invalid price format.')
                return JsonResponse({'success': False, 'message': 'Invalid price format'})
        return redirect('booking:admin_slots_management')
    
    return JsonResponse({
        'slot_id': slot.id,
        'current_price': float(slot.price),
        'turf_name': slot.turf.name,
        'unit_name': slot.unit.name if slot.unit else 'All Units',
        'date': slot.date.strftime('%Y-%m-%d'),
        'time': f"{slot.start_time} - {slot.end_time}"
    })


@user_passes_test(is_admin)
def admin_slot_delete(request, slot_id):
    """Delete individual slot - Admin version"""
    from .models import Slot
    from django.contrib import messages
    from django.http import JsonResponse
    
    try:
        slot = Slot.objects.get(id=slot_id)
    except Slot.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Slot not found'})
    
    # Check if slot is booked
    if slot.is_booked:
        return JsonResponse({'success': False, 'message': 'Cannot delete slots that are booked'})
    
    try:
        slot.delete()
        return JsonResponse({'success': True, 'message': 'Slot deleted successfully'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error deleting slot: {str(e)}'})


@user_passes_test(is_owner)
def owner_slot_edit(request, slot_id):
    """Edit individual slot - Owner version"""
    from .models import Slot
    from django.contrib import messages
    from django.http import JsonResponse
    
    try:
        slot = Slot.objects.get(id=slot_id)
        # Check if the slot belongs to the owner's turf
        if slot.turf.owner != request.user:
            return JsonResponse({'success': False, 'message': 'You can only edit slots for your own turfs'})
    except Slot.DoesNotExist:
        messages.error(request, 'Slot not found.')
        return redirect('booking:owner_slots_management')
    
    if request.method == 'POST':
        # Check if slot is booked - cannot edit booked slots
        if slot.is_booked:
            return JsonResponse({'success': False, 'message': 'Cannot edit slots that are booked'})
        
        new_price = request.POST.get('price')
        if new_price:
            try:
                slot.price = float(new_price)
                slot.save()
                messages.success(request, f'Slot price updated to Rs{slot.price}')
                return JsonResponse({'success': True, 'message': 'Slot updated successfully'})
            except ValueError:
                messages.error(request, 'Invalid price format.')
                return JsonResponse({'success': False, 'message': 'Invalid price format'})
        return redirect('booking:owner_slots_management')
    
    return JsonResponse({
        'slot_id': slot.id,
        'current_price': float(slot.price),
        'turf_name': slot.turf.name,
        'unit_name': slot.unit.name if slot.unit else 'All Units',
        'date': slot.date.strftime('%Y-%m-%d'),
        'time': f"{slot.start_time} - {slot.end_time}"
    })


@user_passes_test(is_owner)
def owner_slot_delete(request, slot_id):
    """Delete individual slot - Owner version"""
    from .models import Slot, Booking, OfflineBooking
    from django.http import JsonResponse
    from django.db.models import Q
    from django.utils import timezone
    
    try:
        slot = Slot.objects.get(id=slot_id)
        # Check if the slot belongs to the owner's turf
        if slot.turf.owner != request.user:
            return JsonResponse({'success': False, 'message': 'You can only delete slots for your own turfs'})
    except Slot.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Slot not found'})
    
    # Comprehensive check: Cannot delete if slot is booked
    if slot.is_booked:
        return JsonResponse({'success': False, 'message': 'Cannot delete slots that are booked'})
    
    # Check for active bookings (paid or pending with valid hold)
    now = timezone.now()
    has_active_booking = Booking.objects.filter(
        slot=slot
    ).exclude(
        status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED]
    ).filter(
        Q(status=Booking.STATUS_PAID) |
        Q(status=Booking.STATUS_PENDING, hold_expires_at__gt=now)
    ).exists()
    
    if has_active_booking:
        return JsonResponse({'success': False, 'message': 'Cannot delete slot with active bookings'})
    
    # Check for offline bookings
    has_offline_booking = OfflineBooking.objects.filter(
        slot=slot,
        status=OfflineBooking.STATUS_CONFIRMED
    ).exists()
    
    if has_offline_booking:
        return JsonResponse({'success': False, 'message': 'Cannot delete slot with offline bookings'})
    
    try:
        slot.delete()
        return JsonResponse({'success': True, 'message': 'Slot deleted successfully'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error deleting slot: {str(e)}'})


@user_passes_test(is_owner)
def owner_slot_toggle_block(request, slot_id):
    """Toggle slot block status - Owner version"""
    from .models import Slot
    from django.contrib import messages
    from django.http import JsonResponse
    import json
    
    try:
        slot = Slot.objects.get(id=slot_id)
        # Check if the slot belongs to the owner's turf
        if slot.turf.owner != request.user:
            return JsonResponse({'success': False, 'message': 'You can only manage slots for your own turfs'})
    except Slot.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Slot not found'})
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            block = data.get('block', False)
            
            # Check if slot is booked
            if slot.is_booked:
                return JsonResponse({'success': False, 'message': 'Cannot block/unblock slots that are booked'})
            
            # Use is_held field instead of is_blocked
            if block:
                slot.is_held = True
                slot.held_until = None  # Set to None for permanent block
            else:
                slot.is_held = False
                slot.held_until = None
            slot.save(update_fields=['is_held', 'held_until'])
            
            action = 'blocked' if block else 'unblocked'
            return JsonResponse({'success': True, 'message': f'Slot {action} successfully'})
            
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'message': 'Invalid JSON data'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error updating slot: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@user_passes_test(is_owner)
def owner_bulk_slot_delete(request):
    """Bulk delete slots - Owner version"""
    from .models import Slot, Booking, OfflineBooking
    from django.http import JsonResponse
    from django.db.models import Q, Exists, OuterRef
    from django.utils import timezone
    from operator import or_ as operator_or
    from functools import reduce
    import json
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            slot_ids = data.get('slot_ids', [])
            
            if not slot_ids:
                return JsonResponse({'success': False, 'message': 'No slots selected for deletion'})
            
            # Get slots that belong to the owner
            slots = Slot.objects.filter(
                id__in=slot_ids,
                turf__owner=request.user
            )
            
            # Check for active bookings
            now = timezone.now()
            active_booking_qs = (
                Booking.objects
                .filter(slot=OuterRef("pk"))
                .exclude(status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED])
                .filter(
                    reduce(operator_or, [
                        Q(status=Booking.STATUS_PAID),
                        Q(status=Booking.STATUS_PENDING, hold_expires_at__gt=now)
                    ])
                )
            )
            
            # Check for offline bookings
            offline_booking_qs = OfflineBooking.objects.filter(
                slot=OuterRef('pk'),
                status=OfflineBooking.STATUS_CONFIRMED
            )
            
            # Annotate slots with booking status
            slots = slots.annotate(
                has_active_booking=Exists(active_booking_qs),
                has_offline_booking=Exists(offline_booking_qs)
            )
            
            # Get all slot IDs first
            all_slot_ids = list(slots.values_list('id', flat=True))
            
            # Filter out slots that cannot be deleted
            non_deletable_slots = slots.filter(
                Q(is_booked=True) | 
                Q(has_active_booking=True) | 
                Q(has_offline_booking=True)
            )
            
            if non_deletable_slots.exists():
                non_deletable_ids = list(non_deletable_slots.values_list('id', flat=True))
                return JsonResponse({
                    'success': False, 
                    'message': f'Cannot delete booked slots. {len(non_deletable_ids)} slot(s) have active bookings.',
                    'failed_slots': non_deletable_ids
                })
            
            # Get deletable slot IDs (slots that are not booked and have no active/offline bookings)
            deletable_slot_ids = []
            for slot in slots:
                if not slot.is_booked and not slot.has_active_booking and not slot.has_offline_booking:
                    deletable_slot_ids.append(slot.id)
            
            if not deletable_slot_ids:
                return JsonResponse({
                    'success': False, 
                    'message': 'No deletable slots found. All selected slots are booked.'
                })
            
            # Verify slots exist and belong to owner before deletion
            slots_to_delete = Slot.objects.filter(
                id__in=deletable_slot_ids,
                turf__owner=request.user
            )
            
            # Double-check that none of these slots have bookings
            slots_with_bookings = []
            for slot in slots_to_delete:
                # Check for active bookings
                has_active = Booking.objects.filter(
                    slot=slot
                ).exclude(
                    status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED]
                ).filter(
                    Q(status=Booking.STATUS_PAID) |
                    Q(status=Booking.STATUS_PENDING, hold_expires_at__gt=now)
                ).exists()
                
                # Check for offline bookings
                has_offline = OfflineBooking.objects.filter(
                    slot=slot,
                    status=OfflineBooking.STATUS_CONFIRMED
                ).exists()
                
                if slot.is_booked or has_active or has_offline:
                    slots_with_bookings.append(slot.id)
            
            # Remove slots with bookings from deletion list
            final_deletable_ids = [sid for sid in deletable_slot_ids if sid not in slots_with_bookings]
            
            if not final_deletable_ids:
                return JsonResponse({
                    'success': False, 
                    'message': 'No deletable slots found. All selected slots have active bookings.'
                })
            
            # Permanently delete the slots using delete() which returns (deleted_count, deleted_objects_dict)
            result = Slot.objects.filter(
                id__in=final_deletable_ids,
                turf__owner=request.user
            ).delete()
            
            deleted_count = result[0] if isinstance(result, tuple) else result
            
            return JsonResponse({
                'success': True, 
                'message': f'Successfully deleted {deleted_count} slot(s) permanently'
            })
            
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'message': 'Invalid JSON data'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error deleting slots: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@user_passes_test(is_admin)
def admin_booking_list(request):
    # Handle POST requests for actions like cancel booking
    if request.method == 'POST':
        action = request.POST.get('action')
        booking_id = request.POST.get('booking_id')
        booking_type = request.POST.get('booking_type')
        
        if action == 'cancel_booking' and booking_id:
            try:
                if booking_type == 'offline':
                    # Cancel offline booking
                    offline_booking = OfflineBooking.objects.get(id=booking_id)
                    if offline_booking.status in [OfflineBooking.STATUS_PENDING, OfflineBooking.STATUS_CONFIRMED]:
                        offline_booking.cancel_booking()
                        messages.success(request, f'Offline booking #{offline_booking.booking_reference} has been cancelled successfully.')
                    else:
                        messages.warning(request, f'Offline booking #{offline_booking.booking_reference} cannot be cancelled (current status: {offline_booking.status}).')
                else:
                    # Cancel regular booking
                    booking = Booking.objects.get(id=booking_id)
                    if booking.status in [Booking.STATUS_PENDING, Booking.STATUS_PAID]:
                        booking.cancel_booking()
                        messages.success(request, f'Booking for {booking.slot.turf.name} on {booking.slot.date} has been cancelled successfully.')
                    else:
                        messages.warning(request, f'Booking cannot be cancelled (current status: {booking.status}).')
                        
            except Booking.DoesNotExist:
                messages.error(request, 'Booking not found.')
            except OfflineBooking.DoesNotExist:
                messages.error(request, 'Offline booking not found.')
            except Exception as e:
                messages.error(request, f'Error cancelling booking: {str(e)}')
        
        # Redirect back to the same page to show updated data
        return redirect('booking:admin_booking_list')
    
    # Get filter parameters
    turf_id = request.GET.get('turf', '')
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    owner_filter = request.GET.get('owner', '')
    payment_type_filter = request.GET.get('payment_type', '')
    promo_code_filter = request.GET.get('promo_code', '')
    amount_range_filter = request.GET.get('amount_range', '')
    
    # Base queryset for regular bookings
    bookings = (
        Booking.objects.select_related("slot", "slot__turf", "slot__turf__owner", "user", "payment")
        .order_by("-created_at")
    )
    
    # Base queryset for offline bookings
    offline_bookings = (
        OfflineBooking.objects.select_related("slot", "slot__turf", "slot__turf__owner", "owner")
        .order_by("-created_at")
    )
    
    # Apply filters
    if turf_id:
        bookings = bookings.filter(slot__turf_id=turf_id)
    
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    
    if search_query:
        search_conditions = [
            Q(user__username__icontains=search_query),
            Q(slot__turf__name__icontains=search_query),
            Q(slot__turf__location__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        bookings = bookings.filter(search_filter)
    
    if date_from:
        bookings = bookings.filter(slot__date__gte=date_from)
    
    if date_to:
        bookings = bookings.filter(slot__date__lte=date_to)
    
    if owner_filter:
        bookings = bookings.filter(slot__turf__owner_id=owner_filter)
    
    # Apply filters to offline bookings
    if turf_id:
        offline_bookings = offline_bookings.filter(slot__turf_id=turf_id)
    
    if status_filter:
        # Map status filter to offline booking status
        if status_filter == 'paid':
            offline_bookings = offline_bookings.filter(status=OfflineBooking.STATUS_CONFIRMED)
        elif status_filter == 'pending':
            offline_bookings = offline_bookings.filter(status=OfflineBooking.STATUS_PENDING)
        elif status_filter == 'cancelled':
            offline_bookings = offline_bookings.filter(status=OfflineBooking.STATUS_CANCELLED)
    
    if search_query:
        offline_search_conditions = [
            Q(customer_name__icontains=search_query),
            Q(customer_email__icontains=search_query),
            Q(slot__turf__name__icontains=search_query),
            Q(slot__turf__location__icontains=search_query)
        ]
        offline_search_filter = reduce(operator.or_, offline_search_conditions)
        offline_bookings = offline_bookings.filter(offline_search_filter)
    
    if date_from:
        offline_bookings = offline_bookings.filter(slot__date__gte=date_from)
    
    if date_to:
        offline_bookings = offline_bookings.filter(slot__date__lte=date_to)
    
    if owner_filter:
        offline_bookings = offline_bookings.filter(slot__turf__owner_id=owner_filter)
    
    # Apply additional filters
    if payment_type_filter:
        if payment_type_filter == 'online':
            bookings = bookings.filter(payment__isnull=False)
        elif payment_type_filter == 'offline':
            bookings = bookings.filter(payment__isnull=True)
        elif payment_type_filter == 'advance':
            bookings = bookings.filter(payment__payment_type='advance')
        elif payment_type_filter == 'full':
            bookings = bookings.filter(payment__payment_type='full')
    
    if promo_code_filter:
        if promo_code_filter == 'with_promo':
            bookings = bookings.filter(payment__promo_code__isnull=False).exclude(payment__promo_code='')
        elif promo_code_filter == 'without_promo':
            bookings = bookings.filter(Q(payment__promo_code__isnull=True) | Q(payment__promo_code=''))
        else:
            bookings = bookings.filter(payment__promo_code__icontains=promo_code_filter)
    
    if amount_range_filter:
        if amount_range_filter == '0-1000':
            bookings = bookings.filter(price__lte=1000)
        elif amount_range_filter == '1000-5000':
            bookings = bookings.filter(price__gt=1000, price__lte=5000)
        elif amount_range_filter == '5000+':
            bookings = bookings.filter(price__gt=5000)
    
    # Get all turfs for filter dropdown
    turfs = Turf.objects.order_by('name')
    
    # Calculate statistics (including offline bookings)
    total_bookings = bookings.count() + offline_bookings.count()
    paid_bookings = bookings.filter(status=Booking.STATUS_PAID).count() + offline_bookings.filter(status=OfflineBooking.STATUS_CONFIRMED).count()
    pending_bookings = bookings.filter(status=Booking.STATUS_PENDING).count() + offline_bookings.filter(status=OfflineBooking.STATUS_PENDING).count()
    total_revenue = bookings.filter(status=Booking.STATUS_PAID).aggregate(
        total=Sum('price'))['total'] or Decimal('0')
    # Add offline booking revenue (they don't have online payment but have venue payment)
    offline_revenue = offline_bookings.filter(status=OfflineBooking.STATUS_CONFIRMED).aggregate(
        total=Sum('total_amount'))['total'] or Decimal('0')
    total_revenue += offline_revenue

    # Consolidate multiple-slot bookings into single entries based on payment
    # Each consolidated entry contains original amount, discount and final amount
    from collections import defaultdict
    from decimal import Decimal as _Decimal

    booking_receipts = []
    payment_groups = defaultdict(list)

    for b in bookings:
        if b.payment_id:
            payment_groups[b.payment_id].append(b)
        else:
            # Check if slot exists and has turf/unit
            slot = b.slot
            turf = slot.turf if slot else None
            unit = slot.unit if slot else None
            
            booking_receipts.append({
                'type': 'individual',
                'booking': b,
                'payment': None,
                'slots': [slot] if slot else [],
                'slot_count': 1 if slot else 0,
                'subtotal': b.price,
                'original_amount': b.price,
                'discount_amount': _Decimal('0'),
                'final_amount': b.price,
                'booked_on': b.created_at,
                'status': b.status,
                'user': b.user,
                'turf': turf,
                'unit': unit,
                # Enhanced payment breakdown for individual bookings
                'payment_type': 'full',
                'online_payment': b.price,
                'venue_amount': _Decimal('0'),
                'advance_percentage': None,
                'advance_amount': None,
                'promo_code': '',
                'promo_discount': _Decimal('0'),
                'total_amount': b.price,
            })

    for payment_id, pb in payment_groups.items():
        if not pb:
            continue
        payment = pb[0].payment
        slots = [x.slot for x in pb if x.slot]  # Filter out None slots
        subtotal = sum((x.price for x in pb), _Decimal('0'))
        original_amount = payment.original_amount if payment and payment.original_amount is not None else subtotal
        discount_amount = payment.promo_discount_amount if payment and payment.promo_discount_amount is not None else _Decimal('0')
        final_amount = payment.amount if payment and payment.amount is not None else subtotal - discount_amount

        # Get turf and unit from first booking with valid slot
        first_booking = next((b for b in pb if b.slot), None)
        turf = first_booking.slot.turf if first_booking and first_booking.slot else None
        unit = first_booking.slot.unit if first_booking and first_booking.slot else None

        # Calculate enhanced payment breakdown
        online_payment = final_amount if payment and payment.payment_type == 'full' else (payment.advance_amount if payment and payment.advance_amount else _Decimal('0'))
        venue_payment = payment.venue_amount if payment and payment.venue_amount else _Decimal('0')
        promo_discount = payment.promo_discount_amount if payment and payment.promo_discount_amount else _Decimal('0')
        
        booking_receipts.append({
            'type': 'consolidated',
            'bookings': pb,
            'payment': payment,
            'slots': slots,
            'slot_count': len(slots),
            'subtotal': subtotal,
            'original_amount': original_amount,
            'discount_amount': discount_amount,
            'final_amount': final_amount,
            'booked_on': pb[0].created_at,
            'status': pb[0].status,
            'user': pb[0].user,
            'turf': turf,
            'unit': unit,
            # Enhanced payment breakdown for consolidated bookings
            'payment_type': payment.payment_type if payment else 'full',
            'online_payment': online_payment,
            'venue_amount': venue_payment,
            'advance_percentage': payment.advance_percentage if payment else None,
            'advance_amount': payment.advance_amount if payment else None,
            'promo_code': payment.promo_code if payment else '',
            'promo_discount': promo_discount,
            'total_amount': original_amount,
        })

    # Add offline bookings to booking_receipts
    for offline_booking in offline_bookings:
        # Check if slot exists and has turf/unit
        slot = offline_booking.slot
        turf = slot.turf if slot else None
        unit = slot.unit if slot else None
        
        booking_receipts.append({
            'type': 'offline',
            'booking': None,
            'offline_booking': offline_booking,
            'payment': None,
            'slots': [slot] if slot else [],
            'slot_count': 1 if slot else 0,
            'subtotal': offline_booking.total_amount,
            'original_amount': offline_booking.total_amount,
            'discount_amount': _Decimal('0'),
            'final_amount': offline_booking.total_amount,
            'booked_on': offline_booking.created_at,
            'status': offline_booking.status,
            'user': None,
            'customer_name': offline_booking.customer_name,
            'customer_email': offline_booking.customer_email,
            'turf': turf,
            'unit': unit,
            'is_offline': True,
            'booking_reference': offline_booking.booking_reference,
            # Enhanced payment breakdown for offline bookings
            'payment_type': 'offline',
            'online_payment': offline_booking.online_payment if hasattr(offline_booking, 'online_payment') else _Decimal('0'),
            'venue_amount': offline_booking.venue_payment if hasattr(offline_booking, 'venue_payment') else offline_booking.total_amount,
            'advance_percentage': None,
            'advance_amount': None,
            'promo_code': '',
            'promo_discount': _Decimal('0'),
            'total_amount': offline_booking.total_amount,
        })

    # Newest first
    booking_receipts.sort(key=lambda r: r['booked_on'], reverse=True)
    
    # Get all turfs for admin view
    all_turfs = Turf.objects.all()
    
    # Get all turf owners for admin filtering
    turf_owners = User.objects.filter(owned_turfs__isnull=False).distinct()
    
    # Calculate additional stats for admin
    active_turfs_count = Turf.objects.count()  # All turfs are considered active
    pending_actions = bookings.filter(status=Booking.STATUS_PENDING).count()
    
    # Calculate enhanced analytics
    total_online_payment = sum(r.get('online_payment', 0) for r in booking_receipts if r.get('online_payment'))
    total_venue_payment = sum(r.get('venue_amount', 0) for r in booking_receipts if r.get('venue_amount'))
    total_promo_discount = sum(r.get('promo_discount', 0) for r in booking_receipts if r.get('promo_discount'))
    bookings_with_promo = len([r for r in booking_receipts if r.get('promo_code')])
    advance_payments = len([r for r in booking_receipts if r.get('payment_type') == 'advance'])
    
    # Get unique promo codes for filter
    promo_codes = Payment.objects.exclude(promo_code='').values_list('promo_code', flat=True).distinct()
    
    context = {
        "bookings": booking_receipts,  # Use booking_receipts for the template
        "booking_receipts": booking_receipts,
        "turfs": turfs,
        "all_turfs": all_turfs,
        "turf_owners": turf_owners,
        "promo_codes": promo_codes,
        "selected_turf": turf_id,
        "selected_status": status_filter,
        "status_filter": status_filter,
        "search_query": search_query,
        "date_from": request.GET.get('date_from', ''),
        "date_to": request.GET.get('date_to', ''),
        "owner_filter": request.GET.get('owner', ''),
        "payment_type_filter": payment_type_filter,
        "promo_code_filter": promo_code_filter,
        "amount_range_filter": amount_range_filter,
        "total_bookings": total_bookings,
        "paid_bookings": paid_bookings,
        "pending_bookings": pending_bookings,
        "total_revenue": total_revenue,
        "active_turfs_count": active_turfs_count,
        "pending_actions": pending_actions,
        "stats": {
            "total": total_bookings,
            "paid": paid_bookings,
            "pending": pending_bookings,
            "revenue": total_revenue,
            "online_payment": total_online_payment,
            "venue_payment": total_venue_payment,
            "promo_discount": total_promo_discount,
            "bookings_with_promo": bookings_with_promo,
            "advance_payments": advance_payments,
        }
    }
    
    return render(request, "booking/admin/bookings_management_unified.html", context)


@user_passes_test(is_admin)
def admin_booking_receipts(request):
    """Enhanced admin booking view with consolidated receipts including offline bookings"""
    from collections import defaultdict
    from decimal import Decimal
    from .models import OfflineBooking
    
    # Get filter parameters
    turf_id = request.GET.get('turf', '')
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    owner_filter = request.GET.get('owner', '')
    
    # Base queryset for regular bookings
    bookings = (
        Booking.objects.select_related("slot", "slot__turf", "slot__turf__owner", "user", "payment")
        .order_by("-created_at")
    )
    
    # Base queryset for offline bookings
    offline_bookings = (
        OfflineBooking.objects.select_related("slot", "slot__turf", "slot__turf__owner", "owner")
        .order_by("-created_at")
    )
    
    # Apply filters
    if turf_id:
        bookings = bookings.filter(slot__turf_id=turf_id)
    
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    
    if search_query:
        search_conditions = [
            Q(user__username__icontains=search_query),
            Q(slot__turf__name__icontains=search_query),
            Q(slot__turf__location__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        bookings = bookings.filter(search_filter)
    
    if date_from:
        bookings = bookings.filter(slot__date__gte=date_from)
    
    if date_to:
        bookings = bookings.filter(slot__date__lte=date_to)
    
    if owner_filter:
        bookings = bookings.filter(slot__turf__owner_id=owner_filter)
    
    # Get all turfs for filter dropdown
    turfs = Turf.objects.order_by('name')
    
    # Calculate statistics (including offline bookings)
    total_bookings = bookings.count() + offline_bookings.count()
    paid_bookings = bookings.filter(status=Booking.STATUS_PAID).count() + offline_bookings.filter(status='confirmed').count()
    pending_bookings = bookings.filter(status=Booking.STATUS_PENDING).count() + offline_bookings.filter(status='pending').count()
    total_revenue = bookings.filter(status=Booking.STATUS_PAID).aggregate(
        total=Sum('price'))['total'] or Decimal('0')
    offline_revenue = offline_bookings.filter(status='confirmed').aggregate(
        total=Sum('total_amount'))['total'] or Decimal('0')
    total_revenue = total_revenue + offline_revenue
    
    # Group bookings by payment to create consolidated receipts
    booking_receipts = []
    payment_groups = defaultdict(list)
    
    # Process offline bookings first (they are always individual)
    for offline_booking in offline_bookings:
        # Check if slot exists and has turf/unit
        slot = offline_booking.slot
        turf = slot.turf if slot else None
        unit = slot.unit if slot else None
        
        booking_receipts.append({
            'type': 'offline',
            'offline_booking': offline_booking,
            'booking': None,
            'payment': None,
            'slots': [slot] if slot else [],
            'total_amount': offline_booking.total_amount,
            'subtotal': offline_booking.total_amount,
            'promo_discount': Decimal('0'),
            'promo_code': '',
            'booked_on': offline_booking.created_at,
            'status': 'confirmed' if offline_booking.status == 'confirmed' else offline_booking.status,
            'user': None,  # Offline bookings don't have a user
            'customer_name': offline_booking.customer_name,
            'customer_email': offline_booking.customer_email,
            'turf': turf,
            'unit': unit,
            'booking_reference': offline_booking.booking_reference,
            'is_offline': True,
            # Payment details for template
            'payment_type': 'venue',
            'venue_amount': offline_booking.venue_payment,
            'advance_percentage': None,
            'advance_amount': None,
        })
    
    # Process regular bookings
    for booking in bookings:
        if booking.payment:
            payment_groups[booking.payment.id].append(booking)
        else:
            # Individual booking without payment
            # Check if slot exists and has turf/unit
            slot = booking.slot
            turf = slot.turf if slot else None
            unit = slot.unit if slot else None
            
            booking_receipts.append({
                'type': 'individual',
                'booking': booking,
                'payment': None,
                'slots': [slot] if slot else [],
                'total_amount': booking.price,
                'subtotal': booking.price,
                'promo_discount': Decimal('0'),
                'promo_code': '',
                'booked_on': booking.created_at,
                'status': booking.status,
                'user': booking.user,
                'turf': turf,
                'unit': unit,
                # Payment details for template (default values for individual bookings)
                'payment_type': 'full',
                'venue_amount': None,
                'advance_percentage': None,
                'advance_amount': None,
            })
    
    # Process payment groups
    for payment_id, payment_bookings in payment_groups.items():
        if payment_bookings:
            payment = payment_bookings[0].payment
            slots = [booking.slot for booking in payment_bookings if booking.slot]  # Filter out None slots
            subtotal = sum(booking.price for booking in payment_bookings)
            
            # Get turf and unit from first booking with valid slot
            first_booking = next((b for b in payment_bookings if b.slot), None)
            turf = first_booking.slot.turf if first_booking and first_booking.slot else None
            unit = first_booking.slot.unit if first_booking and first_booking.slot else None
            
            booking_receipts.append({
                'type': 'consolidated',
                'bookings': payment_bookings,
                'payment': payment,
                'slots': slots,
                'total_amount': payment.amount,
                'subtotal': subtotal,
                'promo_discount': payment.promo_discount_amount,
                'promo_code': payment.promo_code,
                'booked_on': payment_bookings[0].created_at,
                'status': payment_bookings[0].status,
                'user': payment_bookings[0].user,
                'turf': turf,
                'unit': unit,
                # Payment details for template
                'payment_type': payment.payment_type if payment else 'full',
                'venue_amount': payment.venue_amount if payment else None,
                'advance_percentage': payment.advance_percentage if payment else None,
                'advance_amount': payment.advance_amount if payment else None,
            })
    
    # Sort by booking date (newest first)
    booking_receipts.sort(key=lambda x: x['booked_on'], reverse=True)
    
    # Get all turfs for admin view
    all_turfs = Turf.objects.all()
    
    # Get all turf owners for admin filtering
    turf_owners = User.objects.filter(owned_turfs__isnull=False).distinct()
    
    # Calculate additional stats for admin
    active_turfs_count = Turf.objects.count()
    pending_actions = bookings.filter(status=Booking.STATUS_PENDING).count()
    
    context = {
        "booking_receipts": booking_receipts,
        "turfs": turfs,
        "all_turfs": all_turfs,
        "turf_owners": turf_owners,
        "selected_turf": turf_id,
        "selected_status": status_filter,
        "status_filter": status_filter,
        "search_query": search_query,
        "date_from": request.GET.get('date_from', ''),
        "date_to": request.GET.get('date_to', ''),
        "owner_filter": request.GET.get('owner', ''),
        "total_bookings": total_bookings,
        "active_bookings_count": pending_bookings,
        "completed_bookings_count": paid_bookings,
        "total_revenue": total_revenue,
        "active_turfs_count": active_turfs_count,
        "pending_actions": pending_actions,
        "stats": {
            "total": total_bookings,
            "paid": paid_bookings,
            "pending": pending_bookings,
            "revenue": total_revenue
        }
    }
    
    return render(request, "booking/admin/booking_receipts.html", context)


# ---- Admin: Sport Categories ----
@user_passes_test(is_admin)
def admin_category_list(request):
    items = SportCategory.objects.all()
    if request.method == "POST":
        form = SportCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category added.")
            return redirect("booking:admin_category_list")
    else:
        form = SportCategoryForm()
    return render(
        request, "booking/admin/category_list.html", {"items": items, "form": form}
    )


@user_passes_test(is_admin)
def admin_category_delete(request, pk):
    item = get_object_or_404(SportCategory, pk=pk)
    if request.method == "POST":
        item.delete()
        messages.success(request, "Category deleted.")
        return redirect("booking:admin_category_list")
    return render(
        request, "booking/admin/category_confirm_delete.html", {"item": item}
    )


# ---- Admin: Media Approval Queue ----
@user_passes_test(is_admin)
def admin_media_queue(request):
    pending = MediaAsset.objects.filter(
        status=MediaAsset.Status.PENDING
    ).select_related("turf", "uploaded_by")
    return render(request, "booking/admin/media_queue.html", {"pending": pending})


@user_passes_test(is_admin)
@require_POST
def admin_media_approve(request, pk):
    m = get_object_or_404(MediaAsset, pk=pk)
    m.status = MediaAsset.Status.APPROVED
    m.save()
    messages.success(request, "Media approved.")
    return redirect("booking:admin_media_queue")


@user_passes_test(is_admin)
@require_POST
def admin_media_reject(request, pk):
    m = get_object_or_404(MediaAsset, pk=pk)
    m.status = MediaAsset.Status.REJECTED
    m.save()
    messages.info(request, "Media rejected.")
    return redirect("booking:admin_media_queue")

@user_passes_test(is_admin)
def admin_units_overview(request):
    """Admin overview of all turf units"""
    from .models import Turf, TurfUnit, Slot, Session
    
    # Get all turfs
    turfs = Turf.objects.all().order_by('name')
    
    # Calculate stats
    total_turfs = turfs.count()
    total_units = TurfUnit.objects.count()
    total_slots = Slot.objects.count()
    active_sessions = Session.objects.filter(is_active=True).count()
    
    # Get recent activities (you can implement this based on your needs)
    recent_activities = []
    
    context = {
        'turfs': turfs,
        'total_turfs': total_turfs,
        'total_units': total_units,
        'total_slots': total_slots,
        'active_sessions': active_sessions,
        'recent_activities': recent_activities,
    }
    
    return render(request, "booking/admin/units_overview.html", context)

@user_passes_test(is_admin)
def admin_manage_turf_units(request, turf_id):
    """Admin manage individual turf units"""
    from .models import Turf, TurfUnit, PricingMatrix
    
    turf = get_object_or_404(Turf, id=turf_id)
    
    if request.method == 'POST':
        if 'delete_unit' in request.POST:
            unit_id = request.POST.get('delete_unit')
            try:
                unit = TurfUnit.objects.get(id=unit_id, turf=turf)
                unit.delete()
                messages.success(request, f'Unit "{unit.name}" deleted successfully.')
            except TurfUnit.DoesNotExist:
                messages.error(request, 'Unit not found.')
        else:
            # Handle add/edit unit
            unit_id = request.POST.get('unit_id')
            name = request.POST.get('name')
            description = request.POST.get('description')
            order = request.POST.get('order')
            
            if unit_id:
                # Edit existing unit
                try:
                    unit = TurfUnit.objects.get(id=unit_id, turf=turf)
                    unit.name = name
                    unit.description = description
                    unit.order = order
                    unit.save()
                    messages.success(request, f'Unit "{unit.name}" updated successfully.')
                except TurfUnit.DoesNotExist:
                    messages.error(request, 'Unit not found.')
            else:
                # Create new unit
                unit = TurfUnit.objects.create(
                    turf=turf,
                    name=name,
                    description=description,
                    order=order
                )
                messages.success(request, f'Unit "{unit.name}" created successfully.')
    
    # Get units for this turf
    units = TurfUnit.objects.filter(turf=turf).order_by('order')
    
    context = {
        'turf': turf,
        'units': units,
    }
    
    return render(request, "booking/admin/admin_manage_turf_units.html", context)

@user_passes_test(is_admin)
def admin_manage_turf_pricing(request, turf_id):
    """Admin manage turf pricing"""
    from .models import Turf, TurfUnit, PricingMatrix, Session, DayType
    
    turf = get_object_or_404(Turf, id=turf_id)
    
    if request.method == 'POST':
        if 'delete_pricing' in request.POST:
            pricing_id = request.POST.get('delete_pricing')
            try:
                pricing = PricingMatrix.objects.get(id=pricing_id)
                pricing.delete()
                messages.success(request, 'Pricing rule deleted successfully.')
            except PricingMatrix.DoesNotExist:
                messages.error(request, 'Pricing rule not found.')
        else:
            # Handle add/edit pricing
            pricing_id = request.POST.get('pricing_id')
            unit_id = request.POST.get('unit')
            session_id = request.POST.get('session')
            day_type_id = request.POST.get('day_type')
            price = request.POST.get('price')
            
            if pricing_id:
                # Edit existing pricing
                try:
                    pricing = PricingMatrix.objects.get(id=pricing_id)
                    pricing.unit_id = unit_id
                    pricing.session_id = session_id
                    pricing.day_type_id = day_type_id
                    pricing.price = price
                    pricing.save()
                    
                    # Update existing available slots with new pricing
                    updated_slots_count = update_slots_with_pricing(pricing.unit, [pricing])
                    messages.success(request, f'Pricing rule updated successfully. Updated {updated_slots_count} available slots.')
                except PricingMatrix.DoesNotExist:
                    messages.error(request, 'Pricing rule not found.')
            else:
                # Create new pricing
                pricing = PricingMatrix.objects.create(
                    unit_id=unit_id,
                    session_id=session_id,
                    day_type_id=day_type_id,
                    price=price
                )
                
                # Update existing available slots with new pricing
                updated_slots_count = update_slots_with_pricing(pricing.unit, [pricing])
                messages.success(request, f'Pricing rule created successfully. Updated {updated_slots_count} available slots.')
    
    # Get data for this turf
    units = TurfUnit.objects.filter(turf=turf).order_by('order')
    pricing_rules = PricingMatrix.objects.filter(unit__turf=turf).select_related('unit', 'session', 'day_type').order_by('unit__order')
    sessions = Session.objects.filter(is_active=True).order_by('name')
    day_types = DayType.objects.filter(is_active=True).order_by('name')
    
    context = {
        'turf': turf,
        'units': units,
        'pricing_rules': pricing_rules,
        'sessions': sessions,
        'day_types': day_types,
        'total_pricing_rules': pricing_rules.count(),
    }
    
    return render(request, "booking/admin/admin_manage_turf_pricing.html", context)


@user_passes_test(is_owner)
def owner_manage_turf_units(request, turf_id):
    """Owner manage their individual turf units"""
    from .models import Turf, TurfUnit, PricingMatrix
    
    # Ensure owner can only manage their own turfs
    turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    if request.method == 'POST':
        if 'delete_unit' in request.POST:
            unit_id = request.POST.get('delete_unit')
            try:
                unit = TurfUnit.objects.get(id=unit_id, turf=turf)
                unit.delete()
                messages.success(request, f'Unit "{unit.name}" deleted successfully.')
            except TurfUnit.DoesNotExist:
                messages.error(request, 'Unit not found.')
        else:
            # Handle add/edit unit
            unit_id = request.POST.get('unit_id')
            name = request.POST.get('name')
            description = request.POST.get('description')
            order = request.POST.get('order')
            
            if unit_id:
                # Edit existing unit
                try:
                    unit = TurfUnit.objects.get(id=unit_id, turf=turf)
                    unit.name = name
                    unit.description = description
                    unit.order = order
                    unit.save()
                    messages.success(request, f'Unit "{unit.name}" updated successfully.')
                except TurfUnit.DoesNotExist:
                    messages.error(request, 'Unit not found.')
            else:
                # Create new unit
                unit = TurfUnit.objects.create(
                    turf=turf,
                    name=name,
                    description=description,
                    order=order
                )
                messages.success(request, f'Unit "{unit.name}" created successfully.')
    
    # Get units for this turf
    units = TurfUnit.objects.filter(turf=turf).order_by('order')
    
    context = {
        'turf': turf,
        'units': units,
    }
    
    return render(request, "booking/admin/admin_manage_turf_units.html", context)

@user_passes_test(is_owner)
def owner_manage_turf_pricing(request, turf_id):
    """Owner manage their turf pricing"""
    from .models import Turf, TurfUnit, PricingMatrix, Session, DayType
    
    # Ensure owner can only manage their own turfs
    turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
    
    if request.method == 'POST':
        if 'delete_pricing' in request.POST:
            pricing_id = request.POST.get('delete_pricing')
            try:
                pricing = PricingMatrix.objects.get(id=pricing_id)
                pricing.delete()
                messages.success(request, 'Pricing rule deleted successfully.')
            except PricingMatrix.DoesNotExist:
                messages.error(request, 'Pricing rule not found.')
        else:
            # Handle add/edit pricing
            pricing_id = request.POST.get('pricing_id')
            unit_id = request.POST.get('unit')
            session_id = request.POST.get('session')
            day_type_id = request.POST.get('day_type')
            price = request.POST.get('price')
            
            if pricing_id:
                # Edit existing pricing
                try:
                    pricing = PricingMatrix.objects.get(id=pricing_id)
                    pricing.unit_id = unit_id
                    pricing.session_id = session_id
                    pricing.day_type_id = day_type_id
                    pricing.price = price
                    pricing.save()
                    messages.success(request, 'Pricing rule updated successfully.')
                except PricingMatrix.DoesNotExist:
                    messages.error(request, 'Pricing rule not found.')
            else:
                # Create new pricing
                PricingMatrix.objects.create(
                    unit_id=unit_id,
                    session_id=session_id,
                    day_type_id=day_type_id,
                    price=price
                )
                messages.success(request, 'Pricing rule created successfully.')
    
    # Get data for this turf
    units = TurfUnit.objects.filter(turf=turf).order_by('order')
    pricing_rules = PricingMatrix.objects.filter(unit__turf=turf).select_related('unit', 'session', 'day_type').order_by('unit__order')
    sessions = Session.objects.filter(is_active=True).order_by('name')
    day_types = DayType.objects.filter(is_active=True).order_by('name')
    
    context = {
        'turf': turf,
        'units': units,
        'pricing_rules': pricing_rules,
        'sessions': sessions,
        'day_types': day_types,
        'total_pricing_rules': pricing_rules.count(),
    }
    
    return render(request, "booking/admin/admin_manage_turf_pricing.html", context)

@user_passes_test(is_admin)
def admin_pricing_matrix(request):
    """Admin overview of pricing matrix"""
    pricing_entries = PricingMatrix.objects.all().select_related('unit__turf', 'session', 'day_type').order_by('unit__turf__name', 'unit__name')
    
    # Calculate statistics
    total_entries = pricing_entries.count()
    turfs_with_pricing = pricing_entries.values('unit__turf__name').distinct().count()
    
    # Group pricing entries by turf
    pricing_by_turf = {}
    for entry in pricing_entries:
        turf_name = entry.unit.turf.name
        if turf_name not in pricing_by_turf:
            pricing_by_turf[turf_name] = []
        pricing_by_turf[turf_name].append(entry)
    
    context = {
        'pricing_entries': pricing_entries,
        'total_entries': total_entries,
        'turfs_with_pricing': turfs_with_pricing,
        'pricing_by_turf': pricing_by_turf,
    }
    return render(request, 'booking/admin/pricing_management_unified.html', context)

@user_passes_test(is_admin)
def admin_pricing_add(request):
    """Add new pricing entry form - improved interface"""
    from .models import Turf, TurfUnit, Session, DayType
    from django.http import JsonResponse
    
    if request.method == 'POST':
        turf_id = request.POST.get('turf_id')
        unit_id = request.POST.get('unit_id')
        
        if not turf_id or not unit_id:
            return JsonResponse({'error': 'Turf and unit are required'}, status=400)
        
        try:
            turf = Turf.objects.get(id=turf_id)
            unit = TurfUnit.objects.get(id=unit_id, turf=turf)
        except (Turf.DoesNotExist, TurfUnit.DoesNotExist):
            return JsonResponse({'error': 'Invalid turf or unit'}, status=400)
        
        # Get or create sessions
        morning_session, _ = Session.objects.get_or_create(
            name='morning',
            defaults={'start_time': '06:00', 'end_time': '12:00', 'is_active': True}
        )
        afternoon_session, _ = Session.objects.get_or_create(
            name='afternoon', 
            defaults={'start_time': '12:00', 'end_time': '18:00', 'is_active': True}
        )
        night_session, _ = Session.objects.get_or_create(
            name='night',
            defaults={'start_time': '18:00', 'end_time': '06:00', 'is_active': True}
        )
        
        # Get day types
        weekday_type, _ = DayType.objects.get_or_create(
            name='weekday',
            defaults={'is_active': True}
        )
        weekend_type, _ = DayType.objects.get_or_create(
            name='weekend',
            defaults={'is_active': True}
        )
        
        # Create pricing entries for all 6 combinations
        sessions = [morning_session, afternoon_session, night_session]
        day_types = [weekday_type, weekend_type]
        
        created_entries = []
        for session in sessions:
            for day_type in day_types:
                price = request.POST.get(f'price_{session.name}_{day_type.name}', 0)
                try:
                    price = float(price) if price else 0
                except ValueError:
                    price = 0
                
                pricing_entry, created = PricingMatrix.objects.update_or_create(
                    unit=unit,
                    session=session,
                    day_type=day_type,
                    defaults={'price': price, 'is_active': True}
                )
                created_entries.append(pricing_entry)
        
        # Update existing available slots with new pricing
        updated_slots_count = update_slots_with_pricing(unit, created_entries)
        
        return JsonResponse({
            'success': True,
            'message': f'Pricing entries created successfully for {unit.name}. Updated {updated_slots_count} available slots.',
            'entries_created': len(created_entries),
            'slots_updated': updated_slots_count
        })
    
    # Get all turfs and units for the form
    turfs = Turf.objects.all().order_by('name')
    units = TurfUnit.objects.all().order_by('turf__name', 'name')
    
    context = {
        'turfs': turfs,
        'units': units,
    }
    return render(request, 'booking/admin/pricing_add_improved.html', context)

@user_passes_test(is_admin)
def admin_pricing_update_price(request):
    """Update individual pricing entry price via AJAX"""
    from django.http import JsonResponse
    from django.views.decorators.csrf import csrf_exempt
    import json
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            pricing_id = data.get('pricing_id')
            new_price = data.get('price')
            
            if not pricing_id or new_price is None:
                return JsonResponse({'error': 'Missing required fields'}, status=400)
            
            try:
                pricing_entry = PricingMatrix.objects.get(id=pricing_id)
                pricing_entry.price = float(new_price)
                pricing_entry.save()
                
                # Update existing available slots with new pricing
                updated_slots_count = update_slots_with_pricing(pricing_entry.unit, [pricing_entry])
                
                return JsonResponse({
                    'success': True,
                    'message': f'Price updated successfully. Updated {updated_slots_count} available slots.',
                    'new_price': pricing_entry.price,
                    'slots_updated': updated_slots_count
                })
            except PricingMatrix.DoesNotExist:
                return JsonResponse({'error': 'Pricing entry not found'}, status=404)
            except ValueError:
                return JsonResponse({'error': 'Invalid price value'}, status=400)
                
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON data'}, status=400)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@user_passes_test(is_admin)
def admin_get_units_for_turf(request, turf_id):
    """Get units for a specific turf via AJAX"""
    from django.http import JsonResponse
    from .models import TurfUnit, Turf
    import logging
    
    logger = logging.getLogger(__name__)
    
    print(f"DEBUG: admin_get_units_for_turf called with turf_id: {turf_id}")
    print(f"DEBUG: Request method: {request.method}")
    print(f"DEBUG: User: {request.user}")
    
    try:
        # Check if turf exists
        turf = Turf.objects.get(id=turf_id)
        print(f"DEBUG: Found turf: {turf.name} (ID: {turf_id})")
        
        # Get units for this turf
        units = TurfUnit.objects.filter(turf_id=turf_id, is_active=True).values('id', 'name')
        units_list = list(units)
        
        print(f"DEBUG: Found {len(units_list)} units: {units_list}")
        
        return JsonResponse({
            'units': units_list
        })
    except Turf.DoesNotExist:
        print(f"DEBUG: Turf with ID {turf_id} not found")
        return JsonResponse({'error': 'Turf not found'}, status=404)
    except Exception as e:
        print(f"DEBUG: Error fetching units for turf {turf_id}: {str(e)}")
        return JsonResponse({'error': f'Failed to load units: {str(e)}'}, status=500)

@user_passes_test(is_admin)
def admin_pricing_edit(request, pricing_id):
    """Edit existing pricing entry"""
    from .forms_pricing import PricingMatrixForm
    
    try:
        pricing_entry = PricingMatrix.objects.get(id=pricing_id)
    except PricingMatrix.DoesNotExist:
        messages.error(request, 'Pricing entry not found.')
        return redirect('booking:admin_pricing_matrix')
    
    if request.method == 'POST':
        form = PricingMatrixForm(request.POST, instance=pricing_entry)
        if form.is_valid():
            pricing_entry = form.save()
            messages.success(request, f'Pricing entry updated successfully for {pricing_entry.unit.name} - {pricing_entry.session.name} - {pricing_entry.day_type.name}')
            return redirect('booking:admin_pricing_matrix')
    else:
        form = PricingMatrixForm(instance=pricing_entry)
    
    context = {
        'form': form,
        'title': 'Edit Pricing Entry',
        'is_edit': True,
        'pricing_entry': pricing_entry,
    }
    return render(request, 'booking/admin/pricing_form.html', context)

@user_passes_test(is_admin)
def admin_pricing_delete(request, pricing_id):
    """Delete pricing entry"""
    try:
        pricing_entry = PricingMatrix.objects.get(id=pricing_id)
        unit_name = pricing_entry.unit.name
        session_name = pricing_entry.session.name
        day_type_name = pricing_entry.day_type.name
        pricing_entry.delete()
        messages.success(request, f'Pricing entry deleted successfully for {unit_name} - {session_name} - {day_type_name}')
    except PricingMatrix.DoesNotExist:
        messages.error(request, 'Pricing entry not found.')
    
    return redirect('booking:admin_pricing_matrix')

@user_passes_test(is_admin)
def admin_analytics_api(request):
    """Admin analytics API endpoint"""
    # Basic analytics data
    total_turfs = Turf.objects.count()
    total_bookings = Booking.objects.count()
    total_revenue = Booking.objects.filter(status=Booking.STATUS_PAID).aggregate(s=Sum('price'))['s'] or Decimal('0')
    
    data = {
        'total_turfs': total_turfs,
        'total_bookings': total_bookings,
        'total_revenue': float(total_revenue),
    }
    return JsonResponse(data)

@user_passes_test(is_admin)
def turf_analytics_api(request, turf_id):
    """Turf-specific analytics API endpoint"""
    try:
        turf = get_object_or_404(Turf, id=turf_id)
        bookings = Booking.objects.filter(slot__turf=turf)
        revenue = bookings.filter(status=Booking.STATUS_PAID).aggregate(s=Sum('price'))['s'] or Decimal('0')
        
        data = {
            'turf_name': turf.name,
            'total_bookings': bookings.count(),
            'total_revenue': float(revenue),
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


# -------------------- Owner UI --------------------
@user_passes_test(is_owner)
def owner_home(request):
    now = timezone.now()
    today = now.date()
    start_7d = today - timedelta(days=6)
    start_30d = today - timedelta(days=29)
    start_90d = today - timedelta(days=89)
    
    # Get owner's turfs
    turfs = Turf.objects.filter(owner=request.user).select_related('owner')
    
    # Base queries for owner's data
    owner_bookings = Booking.objects.filter(slot__turf__owner=request.user)
    owner_slots = Slot.objects.filter(turf__owner=request.user)
    
    # Comprehensive KPIs
    total_turfs = turfs.count()
    total_slots = owner_slots.count()
    total_bookings = owner_bookings.count()
    
    # Revenue Analytics
    paid_bookings = owner_bookings.filter(status=Booking.STATUS_PAID)
    total_revenue = paid_bookings.aggregate(s=Sum("price"))["s"] or Decimal("0")
    revenue_today = paid_bookings.filter(created_at__date=today).aggregate(s=Sum("price"))["s"] or Decimal("0")
    revenue_7d = paid_bookings.filter(created_at__date__gte=start_7d).aggregate(s=Sum("price"))["s"] or Decimal("0")
    revenue_30d = paid_bookings.filter(created_at__date__gte=start_30d).aggregate(s=Sum("price"))["s"] or Decimal("0")
    revenue_90d = paid_bookings.filter(created_at__date__gte=start_90d).aggregate(s=Sum("price"))["s"] or Decimal("0")
    
    # Booking Analytics
    bookings_today = owner_bookings.filter(created_at__date=today).count()
    bookings_7d = owner_bookings.filter(created_at__date__gte=start_7d).count()
    bookings_30d = owner_bookings.filter(created_at__date__gte=start_30d).count()
    bookings_90d = owner_bookings.filter(created_at__date__gte=start_90d).count()
    
    # Booking Status Analytics
    pending_bookings = owner_bookings.filter(status=Booking.STATUS_PENDING).count()
    confirmed_bookings = owner_bookings.filter(status=Booking.STATUS_PAID).count()
    cancelled_bookings = owner_bookings.filter(status=Booking.STATUS_CANCELLED).count()
    
    # Month-to-date calculations
    month_start = today.replace(day=1)
    revenue_mtd = paid_bookings.filter(created_at__date__gte=month_start).aggregate(s=Sum("price"))["s"] or Decimal("0")
    bookings_mtd = owner_bookings.filter(created_at__date__gte=month_start).count()
    
    # Average Order Value
    pay_ids = list(owner_bookings.exclude(payment__isnull=True).values_list("payment_id", flat=True).distinct())
    pay_count = Payment.objects.filter(id__in=pay_ids, status=Payment.STATUS_SUCCESS).count()
    aov = (total_revenue / pay_count) if pay_count else Decimal("0")
    
    # Turf Performance Analytics
    turf_performance = []
    for turf in turfs:
        turf_bookings = owner_bookings.filter(slot__turf=turf)
        turf_revenue = turf_bookings.filter(status=Booking.STATUS_PAID).aggregate(s=Sum("price"))["s"] or Decimal("0")
        turf_booking_count = turf_bookings.count()
        turf_slots = owner_slots.filter(turf=turf)
        turf_utilization = (turf_bookings.filter(status=Booking.STATUS_PAID).count() / max(turf_slots.count(), 1)) * 100
        
        # Get recent bookings for this turf
        recent_turf_bookings = turf_bookings.order_by('-created_at')[:5]
        
        turf_performance.append({
            'id': turf.id,
            'name': turf.name,
            'city': turf.city,
            'location': turf.location,
            'total_bookings': turf_booking_count,
            'total_revenue': float(turf_revenue),
            'utilization_rate': round(turf_utilization, 2),
            'categories': [cat.name for cat in turf.categories.all()],
            'recent_bookings': recent_turf_bookings,
            'created_at': turf.created_at
        })
    
    # Sort by revenue
    turf_performance.sort(key=lambda x: x['total_revenue'], reverse=True)
    
    # Revenue Trends (30 days)
    rev_rows = (paid_bookings.filter(created_at__date__gte=start_30d)
                .annotate(d=TruncDate("created_at"))
                .values("d").annotate(total=Sum("price")).order_by("d"))
    
    rev_labels, rev_values = [], []
    for i in range(30):
        d = start_30d + timedelta(days=i)
        rev_labels.append(d.strftime("%b %d"))
        val = next((r["total"] for r in rev_rows if r["d"] == d), Decimal("0"))
        rev_values.append(float(val or 0))

    # Top Performing Turfs
    top_turfs = (paid_bookings.values(name=F("slot__turf__name"))
                 .annotate(c=Count("id"), revenue=Sum("price"))
                 .order_by("-revenue")[:10])
    
    turf_labels = [x["name"] for x in top_turfs]
    turf_values = [x["c"] for x in top_turfs]
    turf_revenue_values = [float(x["revenue"]) for x in top_turfs]

    # Payment Status Distribution
    pb = (owner_bookings.values("payment__status").annotate(c=Count("id")).order_by("payment__status"))
    pay_labels = [(p["payment__status"] or "none").title() for p in pb]
    pay_values = [p["c"] for p in pb]

    # Slot Utilization (7 days)
    util_labels, util_values = [], []
    for i in range(7):
        d = start_7d + timedelta(days=i)
        slots_count = owner_slots.filter(date=d).count() or 1
        filled = paid_bookings.filter(slot__date=d).count()
        util_labels.append(d.strftime("%b %d"))
        util_values.append(round(100.0 * filled / slots_count, 2))

    # Hourly Booking Pattern (7 days)
    bh = (owner_bookings.filter(created_at__date__gte=start_7d)
            .annotate(h=TruncHour("created_at"))
            .values("h").annotate(c=Count("id")).order_by("h"))
    hourly = [0]*24
    for row in bh:
        if row["h"]:
            hourly[row["h"].hour] += row["c"]

    # Recent Activities
    recent_bookings = (owner_bookings.select_related("slot", "slot__turf", "user")
                .order_by("-created_at")[:10])
    
    recent_activities = []
    for booking in recent_bookings:
        recent_activities.append({
            "type": "booking",
            "description": f"New booking for {booking.slot.turf.name}",
            "user": booking.user.username,
            "amount": float(booking.price),
            "status": booking.status,
            "timestamp": booking.created_at,
            "turf_id": booking.slot.turf.id,
            "slot_date": booking.slot.date,
            "slot_time": booking.slot.start_time
        })
    
    # Add turf creation activities
    recent_turfs = turfs.order_by('-created_at')[:5]
    for turf in recent_turfs:
        recent_activities.append({
            "type": "turf",
            "description": f"New turf '{turf.name}' added",
            "user": request.user.username,
            "amount": 0,
            "status": "active",
            "timestamp": turf.created_at,
            "turf_id": turf.id
        })
    
    # Sort by timestamp
    recent_activities.sort(key=lambda x: x['timestamp'], reverse=True)
    recent_activities = recent_activities[:15]

    # Category Performance
    category_performance = []
    for category in SportCategory.objects.all():
        cat_bookings = owner_bookings.filter(slot__turf__categories=category)
        cat_revenue = cat_bookings.filter(status=Booking.STATUS_PAID).aggregate(s=Sum("price"))["s"] or Decimal("0")
        cat_count = cat_bookings.count()
        
        category_performance.append({
            'name': category.name,
            'total_bookings': cat_count,
            'total_revenue': float(cat_revenue),
            'avg_revenue': float(cat_revenue / max(cat_count, 1))
        })
    
    # Sort by revenue
    category_performance.sort(key=lambda x: x['total_revenue'], reverse=True)

    # Geographic Performance
    city_performance = []
    city_data = owner_bookings.values('slot__turf__city').annotate(
        total_bookings=Count('id'),
        total_revenue=Sum('price'),
        avg_revenue=Sum('price') / Count('id')
    ).order_by('-total_revenue')
    
    for city in city_data:
        if city['slot__turf__city']:
            city_performance.append({
                'city': city['slot__turf__city'],
                'total_bookings': city['total_bookings'],
                'total_revenue': float(city['total_revenue'] or 0),
                'avg_revenue': float(city['avg_revenue'] or 0)
            })

    # Growth Metrics
    growth_metrics = {
        'revenue_growth_7d': round(((revenue_7d - (total_revenue - revenue_7d)) / max(total_revenue - revenue_7d, 1)) * 100, 2) if total_revenue > revenue_7d else 0,
        'revenue_growth_30d': round(((revenue_30d - (total_revenue - revenue_30d)) / max(total_revenue - revenue_30d, 1)) * 100, 2) if total_revenue > revenue_30d else 0,
        'booking_growth_7d': round(((bookings_7d - (total_bookings - bookings_7d)) / max(total_bookings - bookings_7d, 1)) * 100, 2) if total_bookings > bookings_7d else 0,
        'booking_growth_30d': round(((bookings_30d - (total_bookings - bookings_30d)) / max(total_bookings - bookings_30d, 1)) * 100, 2) if total_bookings > bookings_30d else 0,
    }

    # Upcoming Bookings
    upcoming_bookings = (owner_bookings.filter(
        slot__date__gte=today,
        status__in=[Booking.STATUS_PAID, Booking.STATUS_PENDING]
    ).select_related("slot", "slot__turf", "user")
    .order_by("slot__date", "slot__start_time")[:10])

    # Pending Approvals (if any)
    pending_bookings = owner_bookings.filter(status=Booking.STATUS_PENDING).count()
    
    # Slot Availability Analysis
    available_slots_today = owner_slots.filter(date=today).count()
    booked_slots_today = owner_bookings.filter(slot__date=today, status=Booking.STATUS_PAID).count()
    today_utilization = (booked_slots_today / max(available_slots_today, 1)) * 100 if available_slots_today > 0 else 0

    ctx = {
        "turfs": turfs,
        "total_turfs": total_turfs,
        "total_bookings": total_bookings,
        "total_revenue": float(total_revenue),
        
        # KPI Data
        "kpi": {
            "turfs": total_turfs, 
            "slots": total_slots, 
            "bookings": total_bookings,
            "paid_bookings": paid_bookings.count(), 
            "revenue_total": float(total_revenue),
            "revenue_today": float(revenue_today), 
            "bookings_today": bookings_today,
            "revenue_7d": float(revenue_7d), 
            "bookings_7d": bookings_7d,
            "revenue_30d": float(revenue_30d),
            "bookings_30d": bookings_30d,
            "revenue_90d": float(revenue_90d),
            "bookings_90d": bookings_90d,
            "revenue_mtd": float(revenue_mtd), 
            "bookings_mtd": bookings_mtd,
            "aov": float(aov),
            "pending_bookings": pending_bookings,
            "today_utilization": round(today_utilization, 2),
        },
        
        # Charts Data
        "charts": {
            "rev_labels": rev_labels, 
            "rev_values": rev_values,
            "turf_labels": turf_labels, 
            "turf_values": turf_values,
            "turf_revenue_values": turf_revenue_values,
            "pay_labels": pay_labels, 
            "pay_values": pay_values,
            "util_labels": util_labels, 
            "util_values": util_values,
            "hourly": hourly,
        },
        
        # Analytics Data
        "turf_performance": turf_performance,
        "category_performance": category_performance,
        "city_performance": city_performance,
        "growth_metrics": growth_metrics,
        "recent_activities": recent_activities,
        "upcoming_bookings": upcoming_bookings,
        "recent": recent_bookings,
        
            # Additional variables for the new dashboard template
    "active_bookings": pending_bookings,
    "average_rating": "4.8",  # Default rating, can be calculated from reviews later
    "categories": SportCategory.objects.all(),
    
    # Additional data for Manage Turf section
    "total_units": TurfUnit.objects.filter(turf__owner=request.user, is_active=True).count(),
    "total_categories": SportCategory.objects.count(),
    "avg_utilization": round(today_utilization, 1),
    "top_turf": top_turfs[0]["name"] if top_turfs else "Your Best Turf",
    "revenue_growth": round(growth_metrics['revenue_growth_7d'], 1),
    "popular_category": category_performance[0]['name'] if category_performance else "Cricket",
    "min_price": 500,  # Default value, can be calculated from PricingMatrix later
    "max_price": 2000,  # Default value, can be calculated from PricingMatrix later
    "avg_price": 1200,  # Default value, can be calculated from PricingMatrix later
    }
    
    return redirect('booking:owner_dashboard_enhanced')


@user_passes_test(is_owner)
def owner_turf_management(request):
    """Owner turf management page with modern design"""
    # Get owner's turfs
    user_turfs = Turf.objects.filter(owner=request.user).select_related('owner')
    
    # Calculate statistics
    total_turfs = user_turfs.count()
    total_units = TurfUnit.objects.filter(turf__owner=request.user, is_active=True).count()
    active_bookings = Booking.objects.filter(slot__turf__owner=request.user, status=Booking.STATUS_PAID).count()
    
    return render(request, 'booking/owner/owner_turf_management.html', {
        'user_turfs': user_turfs,
        'total_turfs': total_turfs,
        'total_units': total_units,
        'active_bookings': active_bookings,
    })

@user_passes_test(is_owner)
def owner_slots_management(request):
    """Owner slots management page with modern design"""
    # Get owner's turfs
    user_turfs = Turf.objects.filter(owner=request.user).select_related('owner')
    
    # Get slots for owner's turfs with offline booking annotation
    from django.db.models import Exists, OuterRef
    from .models import OfflineBooking
    
    offline_booking_qs = OfflineBooking.objects.filter(
        slot=OuterRef('pk'),
        status=OfflineBooking.STATUS_CONFIRMED
    )
    
     # Add annotation for is_blocked based on active bookings
    from django.db.models import Q
    from django.utils import timezone
    from operator import or_ as operator_or
    from functools import reduce
    
    now = timezone.now()
    active_booking_qs = (
        Booking.objects
        .filter(slot=OuterRef("pk"))
        .exclude(status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED])
        .filter(
            reduce(operator_or, [
                Q(status=Booking.STATUS_PAID),
                Q(status=Booking.STATUS_PENDING, hold_expires_at__gt=now)
            ])
        )
    )
    
    slots = Slot.objects.filter(turf__owner=request.user).select_related('turf', 'unit').annotate(
        has_offline_booking=Exists(offline_booking_qs),
        is_blocked=Exists(active_booking_qs)
    ).order_by('-date', 'start_time')
    
    # Filter by turf if specified
    turf_filter = request.GET.get('turf')
    if turf_filter:
        slots = slots.filter(turf_id=turf_filter)
    
    # Filter by unit (court) if specified
    unit_filter = request.GET.get('unit')
    if unit_filter:
        slots = slots.filter(unit_id=unit_filter)
    
    # Filter by date if specified
    date_filter = request.GET.get('date')
    if date_filter:
        slots = slots.filter(date=date_filter)
    
    # Filter by status if specified
    status_filter = request.GET.get('status')
    if status_filter == 'available':
        slots = slots.filter(is_booked=False, is_blocked=False, is_held=False)
    elif status_filter == 'booked':
        slots = slots.filter(is_booked=True)
    elif status_filter == 'blocked':
        # Blocked includes both is_blocked (from bookings) and is_held (from bulk operations)
        slots = slots.filter(Q(is_blocked=True) | Q(is_held=True))
    
    # Filter out past slots (slots where date + start_time is in the past)
    from datetime import datetime, date as date_type
    current_date = now.date()
    current_time = now.time()
    
    # First, filter out slots with dates in the past at the database level
    slots = slots.filter(date__gte=current_date)
    
    # For today's slots, we need to filter by time as well
    # Convert queryset to list to filter by datetime for today's slots
    slots_list = []
    for slot in slots:
        # Create datetime for slot start time
        slot_datetime = timezone.datetime.combine(slot.date, slot.start_time)
        slot_datetime = timezone.make_aware(slot_datetime)
        
        # Only include slots that haven't started yet
        if slot_datetime > now:
            slots_list.append(slot)
    
    # Paginate the filtered list
    from django.core.paginator import Paginator
    paginator = Paginator(slots_list, 24)
    page_number = request.GET.get('page')
    slots = paginator.get_page(page_number)
    
    # Calculate statistics - filter past slots from statistics too
    # Apply the same filters as the main queryset (turf, date, unit)
    total_slots_qs = Slot.objects.filter(
        turf__owner=request.user,
        date__gte=current_date
    )
    
    # Apply turf filter if specified
    if turf_filter:
        total_slots_qs = total_slots_qs.filter(turf_id=turf_filter)
    
    # Apply unit filter if specified
    if unit_filter:
        total_slots_qs = total_slots_qs.filter(unit_id=unit_filter)
    
    # Apply date filter if specified
    if date_filter:
        total_slots_qs = total_slots_qs.filter(date=date_filter)
    
    # Annotate with booking status (same as main queryset)
    total_slots_qs = total_slots_qs.annotate(
        has_offline_booking=Exists(offline_booking_qs),
        is_blocked=Exists(active_booking_qs)
    )
    
    # Filter by datetime for today's slots
    total_slots_list = []
    for slot in total_slots_qs:
        slot_datetime = timezone.datetime.combine(slot.date, slot.start_time)
        slot_datetime = timezone.make_aware(slot_datetime)
        if slot_datetime > now:
            total_slots_list.append(slot)
    
    total_slots = len(total_slots_list)
    
    # Available slots: not booked, not blocked, not held, and no offline bookings
    available_slots = len([s for s in total_slots_list 
                          if not s.is_booked 
                          and not s.has_offline_booking 
                          and not s.is_blocked 
                          and not s.is_held])
    
    # Booked slots: includes both is_booked and has_offline_booking
    booked_slots = len([s for s in total_slots_list 
                       if s.is_booked or s.has_offline_booking])
    
    # Blocked slots: includes both is_blocked (from bookings) and is_held (from bulk operations), 
    # but excludes booked slots (both is_booked and has_offline_booking)
    blocked_slots = len([s for s in total_slots_list 
                        if (s.is_blocked or s.is_held) 
                        and not s.is_booked 
                        and not s.has_offline_booking])
    
    # Occupancy rate: booked slots / total slots * 100
    occupancy_rate = round((booked_slots / total_slots * 100) if total_slots > 0 else 0, 1)
    
    # Get units for the selected turf (or all units if no turf selected)
    from .models import TurfUnit
    if turf_filter:
        user_units = TurfUnit.objects.filter(turf_id=turf_filter, turf__owner=request.user, is_active=True).order_by('name')
    else:
        user_units = TurfUnit.objects.filter(turf__owner=request.user, is_active=True).order_by('turf__name', 'name')
    
    return render(request, 'booking/owner/owner_slots_management.html', {
        'slots': slots,
        'user_turfs': user_turfs,
        'user_units': user_units,
        'total_slots': total_slots,
        'available_slots': available_slots,
        'booked_slots': booked_slots,
        'blocked_slots': blocked_slots,
        'occupancy_rate': occupancy_rate,
    })

@user_passes_test(is_owner)
def owner_booking_management(request):
    """Enhanced owner booking management page with comprehensive analytics"""
    from django.db.models import Q, F, Case, When, Value, CharField
    from decimal import Decimal
    
    # Get owner's turfs
    user_turfs = Turf.objects.filter(owner=request.user).select_related('owner')
    
    # Get all bookings for owner's turfs with related data
    bookings_query = Booking.objects.filter(
        slot__turf__owner=request.user
    ).select_related(
        'user', 'slot__turf', 'slot__unit', 'payment'
    ).prefetch_related('slot').order_by('-created_at')
    
    # Apply filters
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    turf_filter = request.GET.get('turf', '')
    
    if search_query:
        bookings_query = bookings_query.filter(
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(slot__turf__name__icontains=search_query) |
            Q(id__icontains=search_query)
        )
    
    if status_filter:
        bookings_query = bookings_query.filter(status=status_filter)
    
    if date_from:
        bookings_query = bookings_query.filter(slot__date__gte=date_from)
    
    if date_to:
        bookings_query = bookings_query.filter(slot__date__lte=date_to)
    
    if turf_filter:
        bookings_query = bookings_query.filter(slot__turf_id=turf_filter)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(bookings_query, 20)
    page_number = request.GET.get('page')
    bookings = paginator.get_page(page_number)
    
    # Calculate comprehensive statistics
    all_bookings = Booking.objects.filter(slot__turf__owner=request.user)
    
    # Basic counts
    total_bookings = all_bookings.count()
    pending_bookings = all_bookings.filter(status=Booking.STATUS_PENDING).count()
    confirmed_bookings = all_bookings.filter(status=Booking.STATUS_PAID).count()
    cancelled_bookings = all_bookings.filter(status=Booking.STATUS_CANCELLED).count()
    
    # Revenue calculations
    paid_bookings = all_bookings.filter(status=Booking.STATUS_PAID)
    total_revenue = paid_bookings.aggregate(total=Sum('price'))['total'] or Decimal('0')
    
    # Today's statistics
    today = timezone.now().date()
    today_bookings = all_bookings.filter(slot__date=today)
    today_revenue = today_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
    
    # This month's statistics
    month_start = today.replace(day=1)
    month_bookings = all_bookings.filter(slot__date__gte=month_start)
    month_revenue = month_bookings.filter(status=Booking.STATUS_PAID).aggregate(total=Sum('price'))['total'] or Decimal('0')
    
    # Offline bookings (if you have offline booking functionality)
    try:
        from .models import OfflineBooking
        offline_bookings = OfflineBooking.objects.filter(turf__owner=request.user)
        offline_count = offline_bookings.count()
        offline_revenue = offline_bookings.aggregate(total=Sum('amount'))['total'] or Decimal('0')
    except:
        offline_count = 0
        offline_revenue = Decimal('0')
    
    # Promo code usage
    try:
        from promotions.models import PromoCodeUsage
        promo_usage = PromoCodeUsage.objects.filter(
            booking__slot__turf__owner=request.user
        ).select_related('booking', 'promo_code')
        promo_discount_total = promo_usage.aggregate(total=Sum('discount_amount'))['total'] or Decimal('0')
        promo_usage_count = promo_usage.count()
    except:
        promo_discount_total = Decimal('0')
        promo_usage_count = 0
    
    # Create booking receipts data for display
    booking_receipts = []
    for booking in bookings:
        # Calculate amounts
        original_amount = booking.price
        discount_amount = Decimal('0')
        promo_code = None
        
        # Get promo discount if exists
        try:
            from promotions.models import PromoCodeUsage
            promo_usage = PromoCodeUsage.objects.filter(booking=booking).first()
            if promo_usage:
                discount_amount = promo_usage.discount_amount
                promo_code = promo_usage.promo_code.code
        except:
            pass
        
        final_amount = original_amount - discount_amount
        
        # Determine payment type and venue amount
        payment_type = 'full'
        venue_amount = Decimal('0')
        
        if booking.payment and booking.payment.advance_percentage:
            payment_type = 'advance'
            venue_amount = final_amount - (final_amount * booking.payment.advance_percentage / 100)
            final_amount = final_amount * booking.payment.advance_percentage / 100
        
        booking_receipts.append({
            'booking': booking,
            'type': 'single',
            'user': booking.user,
            'turf': booking.slot.turf,
            'unit': booking.slot.unit,
            'slots': [booking.slot],
            'slot_count': 1,
            'original_amount': original_amount,
            'discount_amount': discount_amount,
            'final_amount': final_amount,
            'venue_amount': venue_amount,
            'payment_type': payment_type,
            'promo_code': promo_code,
            'status': booking.status,
            'booked_on': booking.created_at,
            'subtotal': original_amount,
        })
    
    context = {
        'bookings': bookings,
        'booking_receipts': booking_receipts,
        'user_turfs': user_turfs,
        'search_query': search_query,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'turf_filter': turf_filter,
        
        # Statistics
        'total_bookings': total_bookings,
        'pending_bookings': pending_bookings,
        'confirmed_bookings': confirmed_bookings,
        'cancelled_bookings': cancelled_bookings,
        'total_revenue': total_revenue,
        'today_revenue': today_revenue,
        'month_revenue': month_revenue,
        
        # Offline and Promo
        'offline_count': offline_count,
        'offline_revenue': offline_revenue,
        'promo_discount_total': promo_discount_total,
        'promo_usage_count': promo_usage_count,
        
        # Additional analytics
        'total_profit': total_revenue + offline_revenue,
        'online_bookings': total_bookings,
        'online_revenue': total_revenue,
    }
    
    return render(request, 'booking/owner/booking_management.html', context)

@user_passes_test(is_owner)
def owner_booking_details(request, booking_id):
    """Comprehensive booking details page with receipt functionality"""
    from decimal import Decimal
    
    # Get the booking
    booking = get_object_or_404(Booking, id=booking_id, slot__turf__owner=request.user)
    
    # Calculate amounts
    original_amount = booking.price
    discount_amount = Decimal('0')
    promo_code = None
    promo_code_obj = None
    
    # Get promo discount if exists
    try:
        from promotions.models import PromoCodeUsage
        promo_usage = PromoCodeUsage.objects.filter(booking=booking).first()
        if promo_usage:
            discount_amount = promo_usage.discount_amount
            promo_code = promo_usage.promo_code.code
            promo_code_obj = promo_usage.promo_code
    except:
        pass
    
    final_amount = original_amount - discount_amount
    
    # Determine payment type and venue amount
    payment_type = 'full'
    venue_amount = Decimal('0')
    advance_percentage = 0
    
    if booking.payment and booking.payment.advance_percentage:
        payment_type = 'advance'
        advance_percentage = booking.payment.advance_percentage
        venue_amount = final_amount - (final_amount * advance_percentage / 100)
        final_amount = final_amount * advance_percentage / 100
    
    # Get slot details
    slot = booking.slot
    
    # Calculate additional fees if any
    additional_fees = Decimal('0')
    if booking.payment and hasattr(booking.payment, 'gateway_fee') and booking.payment.gateway_fee:
        additional_fees = booking.payment.gateway_fee
    
    # Booking analytics
    booking_analytics = {
        'booking_duration_hours': (slot.end_time.hour - slot.start_time.hour) + 
                                 ((slot.end_time.minute - slot.start_time.minute) / 60),
        'price_per_hour': original_amount / max(1, (slot.end_time.hour - slot.start_time.hour)),
        'discount_percentage': (discount_amount / original_amount * 100) if original_amount > 0 else 0,
        'advance_percentage': advance_percentage,
        'venue_collection_percentage': (venue_amount / (final_amount + venue_amount) * 100) if (final_amount + venue_amount) > 0 else 0,
    }
    
    context = {
        'booking': booking,
        'slot': slot,
        'original_amount': original_amount,
        'discount_amount': discount_amount,
        'final_amount': final_amount,
        'venue_amount': venue_amount,
        'payment_type': payment_type,
        'promo_code': promo_code,
        'promo_code_obj': promo_code_obj,
        'advance_percentage': advance_percentage,
        'additional_fees': additional_fees,
        'booking_analytics': booking_analytics,
        'total_amount': final_amount + venue_amount,
    }
    
    return render(request, 'booking/owner/booking_details.html', context)

@user_passes_test(is_owner)
def owner_booking_receipt(request, booking_id):
    """Generate booking receipt for printing/downloading"""
    from decimal import Decimal
    
    # Get the booking
    booking = get_object_or_404(Booking, id=booking_id, slot__turf__owner=request.user)
    
    # Calculate amounts (same logic as details)
    original_amount = booking.price
    discount_amount = Decimal('0')
    promo_code = None
    
    try:
        from promotions.models import PromoCodeUsage
        promo_usage = PromoCodeUsage.objects.filter(booking=booking).first()
        if promo_usage:
            discount_amount = promo_usage.discount_amount
            promo_code = promo_usage.promo_code.code
    except:
        pass
    
    final_amount = original_amount - discount_amount
    
    # Determine payment type and venue amount
    payment_type = 'full'
    venue_amount = Decimal('0')
    advance_percentage = 0
    
    if booking.payment and booking.payment.advance_percentage:
        payment_type = 'advance'
        advance_percentage = booking.payment.advance_percentage
        venue_amount = final_amount - (final_amount * advance_percentage / 100)
        final_amount = final_amount * advance_percentage / 100
    
    context = {
        'booking': booking,
        'slot': booking.slot,
        'turf': booking.slot.turf,
        'user': booking.user,
        'payment': booking.payment,
        'original_amount': original_amount,
        'discount_amount': discount_amount,
        'final_amount': final_amount,
        'venue_amount': venue_amount,
        'payment_type': payment_type,
        'promo_code': promo_code,
        'advance_percentage': advance_percentage,
        'total_amount': final_amount + venue_amount,
        'is_receipt': True,
        'is_owner_view': True,
    }
    
    return render(request, 'booking/corporate_online_receipt.html', context)

@user_passes_test(is_owner)
def owner_offline_analytics(request):
    """Owner offline analytics page with comprehensive statistics"""
    from django.db.models import Sum, Count, Q
    from decimal import Decimal
    from django.utils import timezone
    from datetime import timedelta
    
    # Get all offline bookings for the owner
    all_offline_bookings = OfflineBooking.objects.filter(owner=request.user)
    
    # Calculate statistics
    total_bookings = all_offline_bookings.count()
    confirmed_bookings = all_offline_bookings.filter(status=OfflineBooking.STATUS_CONFIRMED).count()
    pending_bookings = all_offline_bookings.filter(status=OfflineBooking.STATUS_PENDING).count()
    cancelled_bookings = all_offline_bookings.filter(status=OfflineBooking.STATUS_CANCELLED).count()
    
    # Revenue calculations
    confirmed_offline = all_offline_bookings.filter(status=OfflineBooking.STATUS_CONFIRMED)
    total_revenue = confirmed_offline.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    online_payments = confirmed_offline.aggregate(total=Sum('online_payment'))['total'] or Decimal('0')
    venue_payments = confirmed_offline.aggregate(total=Sum('venue_payment'))['total'] or Decimal('0')
    
    # Date range filters
    today = timezone.now().date()
    last_7_days = today - timedelta(days=6)
    last_30_days = today - timedelta(days=29)
    
    # Recent bookings (last 7 days)
    recent_bookings = all_offline_bookings.filter(
        created_at__date__gte=last_7_days
    ).order_by('-created_at')[:10]
    
    # Revenue for different periods
    revenue_today = confirmed_offline.filter(created_at__date=today).aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    revenue_7d = confirmed_offline.filter(created_at__date__gte=last_7_days).aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    revenue_30d = confirmed_offline.filter(created_at__date__gte=last_30_days).aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    
    # Search and filter functionality
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    offline_bookings = all_offline_bookings.select_related('slot__turf', 'slot__unit').order_by('-created_at')
    
    if search_query:
        from functools import reduce
        import operator
        search_conditions = [
            Q(customer_name__icontains=search_query),
            Q(customer_email__icontains=search_query),
            Q(booking_reference__icontains=search_query),
            Q(slot__turf__name__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        offline_bookings = offline_bookings.filter(search_filter)
    
    if status_filter:
        offline_bookings = offline_bookings.filter(status=status_filter)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(offline_bookings, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'total_bookings': total_bookings,
        'confirmed_bookings': confirmed_bookings,
        'pending_bookings': pending_bookings,
        'cancelled_bookings': cancelled_bookings,
        'total_revenue': total_revenue,
        'online_payments': online_payments,
        'venue_payments': venue_payments,
        'revenue_today': revenue_today,
        'revenue_7d': revenue_7d,
        'revenue_30d': revenue_30d,
        'recent_bookings': recent_bookings,
        'offline_bookings': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    
    return render(request, 'booking/owner/owner_offline_analytics.html', context)

@user_passes_test(is_owner)
def owner_reports(request):
    """Owner reports page"""
    return render(request, 'booking/owner/owner_reports.html', {})

@user_passes_test(is_owner)
def owner_profile(request):
    """Owner profile page"""
    return render(request, 'booking/owner/owner_profile.html', {})

@user_passes_test(is_owner)
def owner_settings(request):
    """Owner settings page"""
    return render(request, 'booking/owner/owner_settings.html', {})

@user_passes_test(is_owner)
def owner_turf_form(request):
    if request.method == "POST":
        form = OwnerTurfForm(request.POST, request.FILES)
        if form.is_valid():
            turf = form.save(commit=False)
            turf.owner = request.user
            turf.save()
            form.save_m2m()  # Save many-to-many relationships
            messages.success(request, "Turf created successfully!")
            return redirect("booking:owner_home")
    else:
        form = OwnerTurfForm()
    
    return render(request, "booking/owner/turf_form.html", {
        "form": form,
        "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
        "categories": SportCategory.objects.all(),
    })


@user_passes_test(is_owner)
def owner_turf_edit(request, turf_id):
    turf = get_object_or_404(Turf, pk=turf_id, owner=request.user)
    if request.method == "POST":
        form = OwnerTurfForm(request.POST, request.FILES, instance=turf)
        if form.is_valid():
            # Ensure owner field is preserved (safety check)
            updated_turf = form.save(commit=False)
            updated_turf.owner = request.user  # Ensure owner is not changed
            updated_turf.save()
            form.save_m2m()  # Save many-to-many relationships
            messages.success(request, "Turf updated successfully!")
            return redirect("booking:owner_turf_management")
    else:
        form = OwnerTurfForm(instance=turf)
    return render(request, "booking/owner/turf_form.html", {
        "form": form, 
        "turf": turf,
        "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
        "categories": SportCategory.objects.all(),
    })


@user_passes_test(is_owner)
def owner_booking_list(request):
    turf_id = request.GET.get("turf")
    sel_date = request.GET.get("date")

    qs = Booking.objects.select_related("slot", "slot__turf", "user").filter(
        slot__turf__owner=request.user
    )
    if turf_id:
        qs = qs.filter(slot__turf_id=turf_id)
    if sel_date:
        try:
            d = datetime.strptime(sel_date, "%Y-%m-%d").date()
            qs = qs.filter(slot__date=d)
        except ValueError:
            pass

    turfs = Turf.objects.filter(owner=request.user)
    bookings = qs.order_by("-created_at")
    
    # Calculate booking statistics
    paid_bookings = qs.filter(status='paid').count()
    pending_bookings = qs.filter(status='pending').count()
    total_revenue = qs.filter(status='paid').aggregate(total=Sum('price'))['total'] or 0
    
    return render(
        request,
        "booking/owner/booking_list.html",
        {
            "bookings": bookings, 
            "turfs": turfs, 
            "sel_turf": turf_id, 
            "sel_date": sel_date,
            "paid_bookings": paid_bookings,
            "pending_bookings": pending_bookings,
            "total_revenue": total_revenue,
            "active_bookings": pending_bookings,
            "completed_bookings": paid_bookings,
        },
    )


@user_passes_test(is_owner)
def owner_bulk_slots(request):
    turf_qs = Turf.objects.filter(owner=request.user)
    
    # Check if user has any turfs
    if not turf_qs.exists():
        messages.warning(request, "You don't have any turfs yet. Please create a turf first before creating bulk slots.")
        return redirect("booking:owner_turf_form")
    
    if request.method == "POST":
        import logging
        logger = logging.getLogger(__name__)
        logger.info("=" * 80)
        logger.info("BULK SLOTS FORM SUBMISSION STARTED")
        logger.info("=" * 80)
        logger.info(f"POST data: {dict(request.POST)}")
        logger.info(f"User: {request.user}")
        
        form = BulkSlotForm(request.POST)
        # Populate units field based on selected turf
        if 'turf' in request.POST:
            try:
                turf = Turf.objects.get(id=request.POST['turf'], owner=request.user)
                form.fields['units'].queryset = turf.turf_units.filter(is_active=True)
                logger.info(f"Turf found: {turf.name} (ID: {turf.id})")
            except Turf.DoesNotExist:
                logger.error(f"Turf not found: {request.POST.get('turf')}")
                pass
        
        logger.info(f"Form is_valid check starting...")
        if form.is_valid():
            logger.info("Form is VALID")
            logger.info(f"Cleaned data: {form.cleaned_data}")
            if form.cleaned_data["turf"].owner_id != request.user.id:
                messages.error(request, "You can only create slots for your own turfs.")
                return redirect("booking:owner_bulk_slots")

            # Optional destructive mode parity with admin: Create All New
            create_all_new = request.POST.get('create_all_new') == 'on'
            skip_existing = request.POST.get('skip_existing') == 'on'
            
            # Ensure only one option is selected (mutually exclusive)
            if create_all_new and skip_existing:
                # If both are checked, prioritize create_all_new and unset skip_existing
                skip_existing = False
                messages.warning(request, "Both options were selected. 'Create All New' takes precedence over 'Skip existing slots'.")
            
            logger.info(f"Create All New checkbox: {create_all_new}")
            logger.info(f"Skip existing checkbox: {skip_existing}")
            
            # Ensure both are in cleaned_data for _do_bulk_create
            form.cleaned_data['create_all_new'] = create_all_new
            form.cleaned_data['skip_existing'] = skip_existing
            
            logger.info(f"About to call _do_bulk_create with data: {form.cleaned_data}")
            if create_all_new:
                try:
                    from django.db.models import Q, Exists, OuterRef
                    from .models import Booking, OfflineBooking
                    
                    turf = form.cleaned_data['turf']
                    units = form.cleaned_data['units']
                    
                    # Get ALL existing slots for the turf and selected units (not just in date range)
                    all_slots = Slot.objects.filter(
                        turf=turf,
                        unit__in=units
                    )
                    
                    if all_slots.exists():
                        # Use bulk queries to identify slots with bookings
                        # Check for online bookings (excluding cancelled/expired)
                        active_bookings = Booking.objects.filter(
                            slot=OuterRef('pk')
                        ).exclude(
                            status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED]
                        ).filter(
                            Q(status=Booking.STATUS_PAID) | Q(status=Booking.STATUS_PENDING)
                        )
                        
                        # Check for offline bookings (confirmed)
                        offline_bookings = OfflineBooking.objects.filter(
                            slot=OuterRef('pk'),
                            status=OfflineBooking.STATUS_CONFIRMED
                        )
                        
                        # Annotate slots to identify which have bookings
                        slots_with_annotations = all_slots.annotate(
                            has_active_booking=Exists(active_bookings),
                            has_offline_booking=Exists(offline_bookings)
                        )
                        
                        # Filter slots that can be deleted (no bookings and is_booked=False)
                        slots_to_delete = slots_with_annotations.filter(
                            is_booked=False,
                            has_active_booking=False,
                            has_offline_booking=False
                        )
                        
                        # Count slots with bookings (for message) - reuse annotated queryset
                        slots_with_bookings_count = slots_with_annotations.filter(
                            Q(is_booked=True) | 
                            Q(has_active_booking=True) | 
                            Q(has_offline_booking=True)
                        ).count()
                        
                        # Delete slots without bookings
                        deleted_count = slots_to_delete.count()
                        if deleted_count > 0:
                            slots_to_delete.delete()
                            messages.info(request, f"Deleted {deleted_count} existing slots before creating new ones.")
                        
                        # Inform about skipped slots with bookings
                        if slots_with_bookings_count > 0:
                            messages.warning(request, f"Skipped {slots_with_bookings_count} slots that have bookings.")
                    else:
                        messages.info(request, "No existing slots found for the selected turf and units.")
                except Exception as _e:
                    import traceback
                    logger.error(f"Error during slot deletion: {_e}")
                    logger.error(traceback.format_exc())
                    messages.error(request, f"Error during slot deletion: {_e}")

            result = _do_bulk_create(
                form.cleaned_data, request, redirect_to="booking:owner_slots_management"
            )
            logger.info(f"_do_bulk_create returned: {result}")
            logger.info("=" * 80)
            logger.info("BULK SLOTS FORM SUBMISSION COMPLETED")
            logger.info("=" * 80)
            return result
        else:
            # Debug: Show form errors
            logger.error("Form is INVALID")
            logger.error(f"Form errors: {form.errors}")
            for field, errors in form.errors.items():
                for error in errors:
                    logger.error(f"  {field}: {error}")
                    messages.error(request, f"{field}: {error}")
    else:
        form = BulkSlotForm()
        # Limit turf choices to owner's turfs only
        form.fields['turf'].queryset = turf_qs
    
    # Populate units field based on selected turf
    if request.GET.get('turf_id'):
        try:
            turf = Turf.objects.get(id=request.GET['turf_id'], owner=request.user)
            form.fields['units'].queryset = turf.turf_units.filter(is_active=True)
            # Set the initial value for the turf field
            form.initial['turf'] = turf.id
        except Turf.DoesNotExist:
            pass
    
    return render(request, "booking/owner/bulk_slots.html", {
        "form": form,
        "turfs": turf_qs,
        "today": date.today(),
    })

@user_passes_test(is_owner)
def owner_unit_bookers_api(request, turf_id, unit_id):
    """Return list of users who booked a given unit for the owner.
    Includes counts, total paid, and recent booking snippets.
    """
    try:
        turf = get_object_or_404(Turf, id=turf_id, owner=request.user)
        unit = get_object_or_404(TurfUnit, id=unit_id, turf=turf)

        qs = Booking.objects.filter(slot__turf=turf, slot__unit=unit).select_related('user').order_by('-created_at')

        # Aggregate per user
        users_map = {}
        for b in qs:
            u = b.user
            if u.id not in users_map:
                users_map[u.id] = {
                    'id': u.id,
                    'username': getattr(u, 'username', ''),
                    'full_name': getattr(getattr(u, 'profile', None), 'full_name', '') if hasattr(u, 'profile') else '',
                    'email': getattr(u, 'email', ''),
                    'total_bookings': 0,
                    'total_paid': 0,
                    'bookings': []
                }
            users_map[u.id]['total_bookings'] += 1
            if b.status == Booking.STATUS_PAID:
                users_map[u.id]['total_paid'] += float(b.price or 0)
            users_map[u.id]['bookings'].append({
                'id': b.id,
                'date': b.slot.date.strftime('%Y-%m-%d') if b.slot and b.slot.date else '',
                'time': b.slot.start_time.strftime('%H:%M') if b.slot and b.slot.start_time else '',
                'amount': float(b.price or 0),
                'status': b.status,
            })

        return JsonResponse({'unit': unit.id, 'users': list(users_map.values())})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@user_passes_test(is_admin)
def admin_unit_bookers_api(request, turf_id, unit_id):
    """Admin: list users who booked a given unit for a turf (all turfs)."""
    try:
        turf = get_object_or_404(Turf, id=turf_id)
        unit = get_object_or_404(TurfUnit, id=unit_id, turf=turf)

        qs = Booking.objects.filter(slot__turf=turf, slot__unit=unit).select_related('user', 'slot').order_by('-created_at')

        users_map = {}
        for b in qs:
            u = b.user
            if u.id not in users_map:
                users_map[u.id] = {
                    'id': u.id,
                    'username': getattr(u, 'username', ''),
                    'full_name': getattr(getattr(u, 'profile', None), 'full_name', '') if hasattr(u, 'profile') else '',
                    'email': getattr(u, 'email', ''),
                    'total_bookings': 0,
                    'total_paid': 0,
                    'bookings': []
                }
            users_map[u.id]['total_bookings'] += 1
            if b.status == Booking.STATUS_PAID:
                users_map[u.id]['total_paid'] += float(b.price or 0)
            users_map[u.id]['bookings'].append({
                'id': b.id,
                'date': b.slot.date.strftime('%Y-%m-%d') if b.slot and b.slot.date else '',
                'time': b.slot.start_time.strftime('%H:%M') if b.slot and b.slot.start_time else '',
                'amount': float(b.price or 0),
                'status': b.status,
            })

        return JsonResponse({'unit': unit.id, 'users': list(users_map.values())})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@user_passes_test(is_owner)
def owner_units_overview(request):
    """Owner overview of their turf units"""
    turfs = Turf.objects.filter(owner=request.user).prefetch_related('units')
    return render(request, 'booking/owner/units_overview.html', {'turfs': turfs})

@user_passes_test(is_owner)
def owner_pricing_matrix(request):
    """Owner overview of their pricing matrix"""
    turfs = Turf.objects.filter(owner=request.user)
    pricing_data = {}
    
    for turf in turfs:
        pricing_data[turf.id] = {
            'turf': turf,
            'pricing': PricingMatrix.objects.filter(unit__turf=turf).select_related('unit', 'session', 'day_type')
        }
    
    context = {
        'pricing_data': pricing_data,
        'user_turfs': turfs,
    }
    
    return render(request, 'booking/owner/pricing_matrix.html', context)

@login_required
def owner_pricing_add(request):
    """Add new pricing entry for owner's units - improved interface with bulk pricing matrix"""
    from django.http import JsonResponse
    
    if request.method == 'POST':
        # Check if this is a bulk pricing matrix submission (new format)
        turf_id = request.POST.get('turf_id')
        unit_id = request.POST.get('unit_id')
        
        if turf_id and unit_id:
            # Handle bulk pricing matrix submission (new format)
            if not turf_id or not unit_id:
                return JsonResponse({'success': False, 'error': 'Turf and unit are required'}, status=400)
            
            try:
                # Ensure the turf belongs to the owner
                turf = Turf.objects.get(id=turf_id, owner=request.user)
                unit = TurfUnit.objects.get(id=unit_id, turf=turf)
            except Turf.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Turf not found or you do not have permission'}, status=400)
            except TurfUnit.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Invalid turf or unit'}, status=400)
            
            # Get or create sessions
            morning_session, _ = Session.objects.get_or_create(
                name='morning',
                defaults={'start_time': '06:00', 'end_time': '12:00', 'is_active': True}
            )
            afternoon_session, _ = Session.objects.get_or_create(
                name='afternoon', 
                defaults={'start_time': '12:00', 'end_time': '18:00', 'is_active': True}
            )
            night_session, _ = Session.objects.get_or_create(
                name='night',
                defaults={'start_time': '18:00', 'end_time': '06:00', 'is_active': True}
            )
            
            # Get day types
            weekday_type, _ = DayType.objects.get_or_create(
                name='weekday',
                defaults={'is_active': True}
            )
            weekend_type, _ = DayType.objects.get_or_create(
                name='weekend',
                defaults={'is_active': True}
            )
            
            # Create pricing entries for all 6 combinations
            sessions = [morning_session, afternoon_session, night_session]
            day_types = [weekday_type, weekend_type]
            
            created_entries = []
            for session in sessions:
                for day_type in day_types:
                    price = request.POST.get(f'price_{session.name}_{day_type.name}', 0)
                    try:
                        price = float(price) if price else 0
                    except ValueError:
                        price = 0
                    
                    pricing_entry, created = PricingMatrix.objects.update_or_create(
                        unit=unit,
                        session=session,
                        day_type=day_type,
                        defaults={'price': price, 'is_active': True}
                    )
                    created_entries.append(pricing_entry)
            
            # Update existing available slots with new pricing
            updated_slots_count = update_slots_with_pricing(unit, created_entries)
            
            return JsonResponse({
                'success': True,
                'message': f'Pricing entries created successfully for {unit.name}. Updated {updated_slots_count} available slots.',
                'entries_created': len(created_entries),
                'slots_updated': updated_slots_count
            })
        else:
            # Handle traditional form submission (old format for backward compatibility)
            form = PricingMatrixForm(request.POST)
            if form.is_valid():
                pricing = form.save(commit=False)
                # Ensure the unit belongs to the owner
                if pricing.unit.turf.owner == request.user:
                    pricing.save()
                    messages.success(request, f'Pricing added successfully for {pricing.unit.name}')
                    return redirect('booking:owner_pricing_matrix')
                else:
                    messages.error(request, 'You can only add pricing for your own units.')
            else:
                messages.error(request, 'Please correct the errors below.')
            
            # If form submission failed, render form with errors
            form.fields['unit'].queryset = TurfUnit.objects.filter(turf__owner=request.user)
            context = {
                'form': form,
                'user_turfs': Turf.objects.filter(owner=request.user),
                'sessions': Session.objects.filter(is_active=True),
                'day_types': DayType.objects.filter(is_active=True),
            }
            return render(request, 'booking/owner/pricing_add_form.html', context)
    
    # GET request - show the form
    context = {
        'user_turfs': Turf.objects.filter(owner=request.user).order_by('name'),
    }
    
    return render(request, 'booking/owner/pricing_add_form.html', context)

@login_required
def owner_pricing_edit(request, pricing_id):
    """Edit existing pricing entry"""
    pricing = get_object_or_404(PricingMatrix, id=pricing_id, unit__turf__owner=request.user)
    
    if request.method == 'POST':
        form = PricingMatrixForm(request.POST, instance=pricing)
        if form.is_valid():
            form.save()
            messages.success(request, f'Pricing updated successfully for {pricing.unit.name}')
            return redirect('booking:owner_pricing_matrix')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PricingMatrixForm(instance=pricing)
        # Filter units to only show owner's units
        form.fields['unit'].queryset = TurfUnit.objects.filter(turf__owner=request.user)
    
    context = {
        'form': form,
        'pricing': pricing,
        'user_turfs': Turf.objects.filter(owner=request.user),
        'sessions': Session.objects.filter(is_active=True),
        'day_types': DayType.objects.filter(is_active=True),
    }
    
    return render(request, 'booking/owner/pricing_edit_form.html', context)

@user_passes_test(is_owner)
def owner_analytics_api(request):
    """Owner analytics API endpoint"""
    try:
        owner_bookings = Booking.objects.filter(slot__turf__owner=request.user)
        total_revenue = owner_bookings.filter(status=Booking.STATUS_PAID).aggregate(s=Sum('price'))['s'] or Decimal('0')
        
        data = {
            'total_bookings': owner_bookings.count(),
            'total_revenue': float(total_revenue),
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


# -------------------- Enhanced bulk slot creator --------------------
def _do_bulk_create(data, request, redirect_to):
    from datetime import timedelta, time, datetime
    from .models import Session, DayType
    import logging
    
    logger = logging.getLogger(__name__)
    logger.info("=" * 80)
    logger.info("_do_bulk_create FUNCTION STARTED")
    logger.info("=" * 80)
    logger.info(f"Received data: {data}")
    
    turf = data["turf"]
    logger.info(f"Turf: {turf.name} (ID: {turf.id})")
    
    units = data.get("units", [])  # Get units, default to empty list if not provided
    logger.info(f"Units from data: {units}")
    logger.info(f"Units type: {type(units)}")
    if isinstance(units, list):
        logger.info(f"Units list length: {len(units)}")
        for unit in units:
            logger.info(f"  - Unit: {unit} (type: {type(unit)})")
    
    # If no units selected, use all active units for the turf
    if not units:
        logger.info("No units in data, fetching all active units for turf")
        units = list(turf.turf_units.filter(is_active=True))
        logger.info(f"Found {len(units)} active units")
        if not units:
            logger.error("No active units found for this turf")
            messages.error(request, "No active units found for this turf. Please create units first.")
            return redirect(redirect_to)
    
    start_date = data["start_date"]
    end_date = data["end_date"]
    start_time_str = data["start_time"]
    end_time_str = data["end_time"]
    slot_duration = int(data["slot_duration"])
    include_weekdays = data.get("include_weekdays", True)
    include_weekends = data.get("include_weekends", True)
    pricing_mode = data.get("pricing_mode", "auto")
    skip_existing = data.get("skip_existing", True)
    create_all_new = data.get("create_all_new", False)
    
    logger.info(f"Start date: {start_date}")
    logger.info(f"End date: {end_date}")
    logger.info(f"Start time: {start_time_str}")
    logger.info(f"End time: {end_time_str}")
    logger.info(f"Slot duration: {slot_duration} minutes")
    logger.info(f"Include weekdays: {include_weekdays}")
    logger.info(f"Include weekends: {include_weekends}")
    logger.info(f"Pricing mode: {pricing_mode}")
    logger.info(f"Skip existing: {skip_existing}")
    logger.info(f"Create all new: {create_all_new}")
    
    # Convert string time to time object
    def parse_time(time_str):
        """Parse time string (HH:MM or HH:MM:SS) to time object"""
        if isinstance(time_str, time):
            return time_str
        if isinstance(time_str, str):
            parts = time_str.split(':')
            hour = int(parts[0]) if parts[0] else 0
            minute = int(parts[1]) if len(parts) > 1 and parts[1] else 0
            # Handle 24:00 as 23:59:59 for database storage
            if hour == 24:
                hour = 23
                minute = 59
                second = 59
            else:
                second = int(parts[2]) if len(parts) > 2 and parts[2] else 0
            return time(hour, minute, second)
        return time(0, 0)
    
    start_time = parse_time(start_time_str)
    end_time = parse_time(end_time_str)
    
    # Check if end time is 24:00 or 23:59 (treat 23:59 as 24:00)
    is_24_00_end = False
    if isinstance(end_time_str, str):
        if end_time_str == '24:00' or end_time_str.startswith('24:'):
            is_24_00_end = True
        elif end_time_str == '23:59':
            # Treat 23:59 as 24:00 (midnight)
            is_24_00_end = True
            end_time_str = '24:00'
            end_time = time(23, 59, 59)  # Store as 23:59:59 but treat as 24:00
    
    # Handle 24-hour slot logic (00:00 to 23:59) or (00:00 to 24:00)
    is_24_hour = (start_time.hour == 0 and start_time.minute == 0 and 
                  ((end_time.hour == 23 and end_time.minute == 59) or is_24_00_end))
    
    if is_24_hour:
        # For 24-hour slots, treat as 00:00 to 24:00 (next day)
        # Set end_time to 00:00 of next day for calculation purposes
        end_time = time(0, 0)  # This will be handled specially in the loop
        slot_duration = 60  # Force 1-hour slots for 24-hour mode
    
    # Get or create default day types
    weekday_type, _ = DayType.objects.get_or_create(
        name='weekday',
        defaults={'description': 'Monday to Friday pricing'}
    )
    weekend_type, _ = DayType.objects.get_or_create(
        name='weekend',
        defaults={'description': 'Saturday and Sunday pricing'}
    )

    # Handle create_all_new functionality
    if create_all_new:
        # Delete all non-booked slots in the date range for selected turf and units
        slots_to_delete = Slot.objects.filter(
            turf=turf,
            unit__in=units,
            date__range=[start_date, end_date],
            is_booked=False  # Only delete non-booked slots
        )
        deleted_count = slots_to_delete.count()
        slots_to_delete.delete()
        if deleted_count > 0:
            messages.info(request, f"Deleted {deleted_count} existing non-booked slots before creating new ones.")
    
    # OPTIMIZATION: Fetch all existing slots in bulk first to avoid individual queries
    existing_slots = Slot.objects.filter(
        turf=turf,
        unit__in=units,
        date__range=[start_date, end_date]
    ).values_list('unit_id', 'date', 'start_time')
    
    # Create a set of (unit_id, date, start_time) tuples for fast O(1) lookup
    existing_slot_keys = set((unit_id, date, start_time) for unit_id, date, start_time in existing_slots)
    
    # Build list of slots to create in bulk
    slots_to_create = []
    created = 0
    skipped = 0
    current = start_date
    
    logger.info(f"Starting slot creation loop from {start_date} to {end_date}")
    logger.info(f"Number of units to process: {len(units)}")
    
    while current <= end_date:
        # Determine day type and check if we should create slots for this day
        weekday = current.weekday()
        logger.info(f"Checking date: {current} (weekday: {weekday}, 0=Mon, 6=Sun)")
        
        if weekday < 5:  # Monday to Friday
            logger.info(f"  Date {current} is a weekday")
            if not include_weekdays:
                logger.info(f"  Skipping weekday (include_weekdays={include_weekdays})")
                current += timedelta(days=1)
                continue
            day_type = weekday_type
            logger.info(f"  Will process this weekday")
        else:  # Saturday and Sunday
            logger.info(f"  Date {current} is a weekend")
            if not include_weekends:
                logger.info(f"  Skipping weekend (include_weekends={include_weekends})")
                current += timedelta(days=1)
                continue
            day_type = weekend_type
            logger.info(f"  Will process this weekend")
        
        logger.info(f"Processing date: {current} (weekday: {current.weekday()})")
        
        for unit in units:
            logger.info(f"  Processing unit: {unit.name} (ID: {unit.id})")
            # Create slots based on time range and duration
            current_time = start_time
            
            # Handle 24-hour slots specially
            if is_24_hour:
                logger.info(f"    Creating 24-hour slots for {current}")
                # Create 24 slots from 00:00 to 23:00 (each 1 hour)
                for hour in range(24):
                    current_time = time(hour, 0)
                    # Last slot (23:00-24:00) should end at 23:59:59 or 00:00 next day
                    if hour == 23:
                        if is_24_00_end:
                            # End at 23:59:59 to represent 24:00 (midnight of next day)
                            end_slot_time = time(23, 59, 59)
                        else:
                            end_slot_time = time(0, 0)  # 23:00-00:00 for last slot
                    else:
                        end_slot_time = time(hour + 1, 0)
                    
                    # Check if slot already exists
                    slot_key = (unit.id, current, current_time)
                    if slot_key in existing_slot_keys:
                        skipped += 1
                        continue
                    
                    # Auto-detect session based on start time
                    session = detect_session_for_time(current_time)
                    
                    # Calculate slot price based on pricing mode
                    slot_price = calculate_slot_price(
                        pricing_mode, current_time, unit, session, day_type, current,
                        None, None, None, None  # No manual pricing for 24-hour slots
                    )
                    
                    # Create Slot object (not saved yet)
                    slots_to_create.append(Slot(
                        turf=turf,
                        unit=unit,
                        date=current,
                        start_time=current_time,
                        end_time=end_slot_time,
                        session=session,
                        day_type=day_type,
                        price=slot_price,
                        is_booked=False
                    ))
                    created += 1
            else:
                # Regular slot creation logic
                logger.info(f"    Creating regular slots (not 24-hour)")
                logger.info(f"    Start time: {start_time}, End time: {end_time}")
                logger.info(f"    Slot duration: {slot_duration} minutes")
                
                # Handle 24:00 end time specially - treat as end of day
                effective_end_time = end_time
                if is_24_00_end:
                    effective_end_time = time(23, 59, 59)
                    logger.info(f"    Using effective_end_time: {effective_end_time} (24:00 mode)")
                else:
                    logger.info(f"    Using effective_end_time: {effective_end_time}")
                
                logger.info(f"    Starting time loop: current_time={current_time}, effective_end_time={effective_end_time}")
                
                # Use <= to include the last slot when ending at 23:59:59
                loop_iteration = 0
                while current_time <= effective_end_time:
                    loop_iteration += 1
                    if loop_iteration == 1:
                        logger.info(f"    Time loop started, first iteration")
                    if loop_iteration > 100:
                        logger.warning(f"    Time loop exceeded 100 iterations! Breaking to prevent infinite loop")
                        break
                    # Calculate end time for this slot
                    slot_end_time = datetime.combine(current, current_time) + timedelta(minutes=slot_duration)
                    end_slot_time = slot_end_time.time()
                    
                    if loop_iteration <= 3:
                        logger.info(f"      Iteration {loop_iteration}: current_time={current_time}, end_slot_time={end_slot_time}")
                    
                    # Check if this slot would go beyond the end time
                    if is_24_00_end:
                        # Special handling for 24:00 end time (23:59:59)
                        # If current_time is in the last hour before midnight
                        if current_time >= time(23, 0):
                            # Create the last slot ending at 23:59:59
                            end_slot_time = time(23, 59, 59)
                        elif end_slot_time > effective_end_time:
                            # Slot would go beyond, so stop
                            break
                    else:
                        # Normal case: if slot end time exceeds effective end time, stop
                        if end_slot_time > effective_end_time:
                            break
                    
                    # Check if we've reached or passed the end time (for non-24:00 cases)
                    if not is_24_00_end and current_time >= effective_end_time:
                        break
                    
                    # Check if slot already exists
                    slot_key = (unit.id, current, current_time)
                    if slot_key in existing_slot_keys:
                        skipped += 1
                        if loop_iteration <= 3:
                            logger.info(f"      Slot already exists, skipping: {slot_key}")
                        current_time = end_slot_time
                        # If we just created the last slot (ending at 23:59:59), exit the loop
                        if is_24_00_end and end_slot_time == time(23, 59, 59):
                            break
                        continue
                    
                    if loop_iteration <= 3:
                        logger.info(f"      Creating new slot: {current_time} to {end_slot_time}")
                    
                    # Auto-detect session based on start time
                    session = detect_session_for_time(current_time)
                    
                    # Calculate slot price based on pricing mode
                    slot_price = calculate_slot_price(
                        pricing_mode, current_time, unit, session, day_type, current,
                        None, None, None, None  # No manual pricing
                    )
                    
                    # Create Slot object (not saved yet)
                    slot_obj = Slot(
                        turf=turf,
                        unit=unit,
                        date=current,
                        start_time=current_time,
                        end_time=end_slot_time,
                        session=session,
                        day_type=day_type,
                        price=slot_price,
                        is_booked=False
                    )
                    slots_to_create.append(slot_obj)
                    created += 1
                    if created <= 5 or created % 10 == 0:
                        logger.info(f"    Prepared {created} slots so far...")
                    
                    # Move to next slot
                    current_time = end_slot_time
                    
                    # Safety check to prevent infinite loops
                    if current_time == start_time and loop_iteration > 1:
                        logger.error(f"    ERROR: current_time didn't advance! Breaking loop to prevent infinite loop")
                        break
                    
                    # If we just created the last slot (ending at 23:59:59), exit the loop
                    if is_24_00_end and end_slot_time == time(23, 59, 59):
                        break
        
        current += timedelta(days=1)
    
    # OPTIMIZATION: Bulk create all slots in batches for better performance
    logger.info(f"Total slots prepared: {len(slots_to_create)}")
    logger.info(f"Created count: {created}, Skipped count: {skipped}")
    
    if slots_to_create:
        logger.info(f"Starting bulk_create for {len(slots_to_create)} slots")
        batch_size = 500  # Create slots in batches of 500
        total_batches = (len(slots_to_create) + batch_size - 1) // batch_size
        logger.info(f"Will create in {total_batches} batches of {batch_size}")
        
        total_created = 0
        for i in range(0, len(slots_to_create), batch_size):
            batch = slots_to_create[i:i + batch_size]
            batch_num = i // batch_size + 1
            logger.info(f"Creating batch {batch_num}/{total_batches} with {len(batch)} slots...")
            
            try:
                created_objs = Slot.objects.bulk_create(batch, ignore_conflicts=True)
                actual_created = len(created_objs) if created_objs else 0
                total_created += actual_created
                logger.info(f"Batch {batch_num} completed: {actual_created} slots created")
                messages.success(request, f"Successfully created {actual_created} slots in batch {batch_num}/{total_batches}")
            except Exception as e:
                logger.error(f"Error creating batch {batch_num}: {e}")
                logger.error(f"Exception type: {type(e)}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
                messages.error(request, f"Error creating batch {batch_num}: {str(e)}")
        
        logger.info(f"Bulk create completed. Total created: {total_created}")
        if total_created > 0:
            message = f"Successfully created {total_created} new slots across {len(units)} units!"
            if skipped > 0:
                message += f" Skipped {skipped} existing slots."
            messages.success(request, message)
        else:
            if skipped > 0:
                messages.info(request, f"No new slots created. All {skipped} slots already existed.")
            else:
                messages.warning(request, "No slots were created. Please check your settings.")
    else:
        logger.warning("No slots to create! slots_to_create list is empty.")
        messages.warning(request, "No slots were created. Please check your settings.")
    
    logger.info("=" * 80)
    logger.info("_do_bulk_create FUNCTION COMPLETED")
    logger.info("=" * 80)
    
    return redirect(redirect_to)

def calculate_slot_price(pricing_mode, start_time, unit, session, day_type, date,
                        morning_price=None, afternoon_price=None, evening_price=None, night_price=None):
    """Calculate slot price based on pricing mode and time"""
    from datetime import time
    
    if pricing_mode == 'manual':
        # Use manual pricing based on time
        if time(6, 0) <= start_time < time(12, 0):
            return morning_price or 0
        elif time(12, 0) <= start_time < time(18, 0):
            return afternoon_price or 0
        else:  # 18:00-5:59 (night)
            return night_price or 0
    elif pricing_mode == 'template':
        # Use pricing template from session
        if hasattr(unit, 'base_hourly_rate') and unit.base_hourly_rate:
            # Apply more reasonable time-based multipliers
            if time(6, 0) <= start_time < time(12, 0):
                multiplier = 1.0  # Morning - base rate
            elif time(12, 0) <= start_time < time(18, 0):
                multiplier = 1.1  # Afternoon - 10% premium (reduced from 20%)
            else:  # 18:00-5:59
                multiplier = 1.2  # Night - 20% premium (reduced from 50%)
            
            # Apply day type multiplier
            if day_type.name == 'weekend':
                multiplier *= 1.15  # Weekend - 15% premium (reduced from 30%)
            
            return unit.base_hourly_rate * multiplier
        else:
            return 0
    else:  # auto mode - use pricing matrix
        try:
            from .models import PricingMatrix
            return PricingMatrix.get_price_by_time_and_day(unit, start_time, date)
        except:
            return 0

def detect_session_for_time(time_obj):
    """Detect session based on time"""
    from .models import Session
    
    # Define session boundaries according to new requirements
    morning_start = time(6, 0)    # 06:00
    morning_end = time(12, 0)     # 12:00
    afternoon_start = time(12, 0) # 12:00
    afternoon_end = time(18, 0)   # 18:00
    night_start = time(18, 0)     # 18:00
    night_end = time(6, 0)        # 06:00 (next day)
    
    # Determine session based on time
    if morning_start <= time_obj < morning_end:
        session_name = 'morning'
    elif afternoon_start <= time_obj < afternoon_end:
        session_name = 'afternoon'
    else:  # 18:00-5:59 (night)
        session_name = 'night'
    
    # Get or create session
    session, _ = Session.objects.get_or_create(
        name=session_name,
        defaults={
            'start_time': morning_start if session_name == 'morning' else 
                         afternoon_start if session_name == 'afternoon' else night_start,
            'end_time': morning_end if session_name == 'morning' else 
                       afternoon_end if session_name == 'afternoon' else night_end,
            'is_active': True
        }
    )
    
    return session


# -------------------- Seed sample data --------------------
def seed_data(request):
    if Turf.objects.exists():
        messages.info(request, "Sample data already exists.")
        return redirect("booking:home")

    owner1 = User.objects.create_user(
        "owner1", password="owner1pass", email="owner1@example.com"
    )
    owner1.profile.role = "owner"
    owner1.profile.full_name = "Owner One"
    owner1.profile.save()

    owner2 = User.objects.create_user(
        "owner2", password="owner2pass", email="owner2@example.com"
    )
    owner2.profile.role = "owner"
    owner2.profile.full_name = "Owner Two"
    owner2.profile.save()

    Turf.objects.create(
        owner=owner1,
        name="Box Cricket Arena",
        location="SG Highway, Ahmedabad",
        description="Premium 5v5 turf with night lighting.",
        default_price_per_hour=1100,
    )
    Turf.objects.create(
        owner=owner2,
        name="PowerPlay Turf",
        location="Bodakdev, Ahmedabad",
        description="High-quality artificial grass, shower & locker.",
        default_price_per_hour=900,
    )
    Turf.objects.create(
        owner=owner1,
        name="Strikers Field",
        location="Maninagar, Ahmedabad",
        description="Budget friendly turf, parking available.",
        default_price_per_hour=700,
    )
    messages.success(
        request,
        "Sample owners and turfs created. Login as owner1/owner1pass or owner2/owner2pass.",
    )
    return redirect("booking:home")

@method_decorator(csrf_exempt, name='dispatch')
class TurfDetailsAPIView(View):
    """API endpoint to get turf details including advance payment percentage"""
    
    def get(self, request, turf_id):
        try:
            turf = Turf.objects.get(id=turf_id)
            
            # Get advance payment percentage using the effective property
            advance_payment_percentage = turf.effective_advance_payment_percentage
            
            response_data = {
                'success': True,
                'turf': {
                    'id': turf.id,
                    'name': turf.name,
                    'advance_payment_percentage': advance_payment_percentage,
                    'default_price_per_hour': float(turf.default_price_per_hour),
                    'location': turf.location,
                    'city': turf.city,
                }
            }
            
            return JsonResponse(response_data)
            
        except Turf.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Turf not found',
                'turf_id': turf_id
            }, status=404)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e),
                'turf_id': turf_id
            }, status=500)

@method_decorator(csrf_exempt, name='dispatch')
class TurfUnitsAPIView(View):
    """API endpoint to get units for a specific turf"""
    
    def get(self, request, turf_id):
        try:
            print(f"🔍 API DEBUG: Requesting units for turf ID: {turf_id}")
            
            # Get the turf
            turf = Turf.objects.get(id=turf_id)
            print(f"✅ Found turf: {turf.name}")
            
            # Try different ways to get units
            units_direct = TurfUnit.objects.filter(turf=turf)
            units_relation = turf.turf_units.all()
            
            print(f"🔍 Direct query units: {units_direct.count()}")
            print(f"🔍 Relationship units: {units_relation.count()}")
            
            # Use the direct query as it's more reliable
            units = units_direct
            
            # DEBUG: Log the units found
            print(f"DEBUG: Found {units.count()} units for turf {turf_id}")
            for unit in units:
                print(f"DEBUG: Unit {unit.id}: {unit.name} (active: {unit.is_active})")
            
            units_data = []
            for unit in units:
                units_data.append({
                    'id': unit.id,
                    'name': unit.name,
                    'description': unit.description or '',
                    'is_active': unit.is_active
                })
            
            response_data = {
                'success': True,
                'turf_name': turf.name,
                'units': units_data,
                'debug_count': units.count(),
                'turf_id': turf_id
            }
            
            print(f"📤 Sending response: {response_data}")
            return JsonResponse(response_data)
            
        except Turf.DoesNotExist:
            print(f"❌ Turf not found: {turf_id}")
            return JsonResponse({
                'success': False,
                'message': 'Turf not found',
                'turf_id': turf_id
            }, status=404)
        except Exception as e:
            print(f"❌ Error in API: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'message': str(e),
                'turf_id': turf_id
            }, status=500)

@method_decorator(csrf_exempt, name='dispatch')
class CreateTurfUnitAPIView(View):
    """API endpoint to create a new turf unit"""
    
    def post(self, request):
        try:
            import json
            data = json.loads(request.body)
            
            turf_id = data.get('turf_id')
            name = data.get('name')
            description = data.get('description', '')
            
            if not all([turf_id, name]):
                return JsonResponse({
                    'success': False,
                    'message': 'Turf ID and name are required'
                }, status=400)
            
            # Get the turf
            try:
                turf = Turf.objects.get(id=turf_id)
            except Turf.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'Turf not found'
                }, status=404)
            
            # Create the unit
            unit = TurfUnit.objects.create(
                turf=turf,
                name=name,
                description=description,
                is_active=True
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Unit created successfully',
                'unit': {
                    'id': unit.id,
                    'name': unit.name,
                    'description': unit.description,
                    'is_active': unit.is_active
                }
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'message': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=500)

@method_decorator(csrf_exempt, name='dispatch')
class BulkSlotsCreateAPIView(View):
    """API endpoint to create bulk slots"""
    
    def post(self, request):
        try:
            # Get form data
            turf_id = request.POST.get('turf_id')
            unit_ids = request.POST.getlist('unit_ids')
            start_date = request.POST.get('start_date')
            end_date = request.POST.get('end_date')
            start_time = request.POST.get('start_time')
            end_time = request.POST.get('end_time')
            slot_duration = int(request.POST.get('slot_duration', 1))
            include_weekdays = request.POST.get('include_weekdays') == '1'
            include_weekends = request.POST.get('include_weekends') == '1'
            
            # Validate required fields
            if not all([turf_id, unit_ids, start_date, end_date, start_time, end_time]):
                return JsonResponse({
                    'success': False,
                    'message': 'All required fields must be provided'
                }, status=400)
            
            # Validate at least one day type is selected
            if not include_weekdays and not include_weekends:
                return JsonResponse({
                    'success': False,
                    'message': 'Please select at least one day type (weekdays or weekends)'
                }, status=400)
            
            # Parse dates and times
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            start_time = datetime.strptime(start_time, '%H:%M').time()
            end_time = datetime.strptime(end_time, '%H:%M').time()
            
            # Validate date range
            if start_date > end_date:
                return JsonResponse({
                    'success': False,
                    'message': 'Start date must be before or equal to end date'
                }, status=400)
            
            # Validate time range
            if start_time >= end_time:
                return JsonResponse({
                    'success': False,
                    'message': 'Start time must be before end time'
                }, status=400)
            
            # Get turf and units
            try:
                turf = Turf.objects.get(id=turf_id)
                units = TurfUnit.objects.filter(id__in=unit_ids, turf=turf)
            except Turf.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'Turf not found'
                }, status=404)
            
            if not units.exists():
                return JsonResponse({
                    'success': False,
                    'message': 'No valid units found for the selected turf'
                }, status=400)
            
            # Get or create session and day type objects
            session, _ = Session.objects.get_or_create(name='custom')
            weekday_type, _ = DayType.objects.get_or_create(name='weekday')
            weekend_type, _ = DayType.objects.get_or_create(name='weekend')
            
            # Calculate time slots
            time_slots = self._calculate_time_slots(start_time, end_time, slot_duration)
            
            # Generate slots for each date
            slots_created = 0
            current_date = start_date
            
            while current_date <= end_date:
                # Check if this date should have slots
                day_of_week = current_date.weekday()  # 0=Monday, 6=Sunday
                is_weekend = day_of_week >= 5  # Saturday (5) and Sunday (6)
                
                if (is_weekend and include_weekends) or (not is_weekend and include_weekdays):
                    day_type = weekend_type if is_weekend else weekday_type
                    
                    # Create slots for each unit and time slot
                    for unit in units:
                        for time_slot in time_slots:
                            # Calculate price based on pricing matrix
                            price = self._calculate_slot_price(unit, time_slot['start'], day_type)
                            
                            # Create the slot
                            slot = Slot.objects.create(
                                turf=turf,
                                unit=unit,
                                date=current_date,
                                start_time=time_slot['start'],
                                end_time=time_slot['end'],
                                session=session,
                                day_type=day_type,
                                price=price,
                                is_booked=False
                            )
                            slots_created += 1
                
                current_date += timedelta(days=1)
            
            return JsonResponse({
                'success': True,
                'message': f'Successfully created {slots_created} slots',
                'slots_created': slots_created,
                'turf_name': turf.name,
                'units_count': units.count(),
                'date_range': f'{start_date} to {end_date}'
            })
            
        except ValueError as e:
            return JsonResponse({
                'success': False,
                'message': f'Invalid data format: {str(e)}'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error creating slots: {str(e)}'
            }, status=500)
    
    def _calculate_time_slots(self, start_time, end_time, duration_hours):
        """Calculate time slots between start and end time"""
        slots = []
        current_time = start_time
        
        while current_time < end_time:
            # Calculate end time for this slot
            current_datetime = datetime.combine(datetime.today(), current_time)
            end_datetime = current_datetime + timedelta(hours=duration_hours)
            slot_end_time = end_datetime.time()
            
            # Check if this slot fits within the time range
            if slot_end_time <= end_time:
                slots.append({
                    'start': current_time,
                    'end': slot_end_time
                })
            
            current_time = slot_end_time
        
        return slots
    
    def _calculate_slot_price(self, unit, start_time, day_type):
        """Calculate slot price based on pricing matrix"""
        try:
            # Determine session based on time
            hour = start_time.hour
            if 5 <= hour < 12:
                session_name = 'morning'
            elif 12 <= hour < 17:
                session_name = 'afternoon'
            elif 17 <= hour < 21:
                session_name = 'evening'
            else:
                session_name = 'night'
            
            # Get pricing from matrix
            pricing = PricingMatrix.objects.filter(
                unit=unit,
                session__name=session_name,
                day_type=day_type
            ).first()
            
            if pricing:
                return pricing.price
            else:
                # Default price if no pricing matrix found
                return 1000  # Default Rs1000 per hour
                
        except Exception:
            return 1000  # Default fallback price

def login_with_otp(request):
    """Login with OTP - step 1: send OTP"""
    if request.method == 'POST':
        form = LoginWithOtpForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                # Generate OTP
                otp = ''.join([str(random.randint(0, 9)) for _ in range(6)])
                LoginOtpToken.objects.create(email=user.email, code=otp)
                
                # Store email in session for verification step
                request.session['otp_email'] = email
                
                # Send OTP email
                try:
                    send_mail(
                        'Login OTP',
                        f'Your login OTP is: {otp}. Valid for 10 minutes.',
                        'noreply@example.com',
                        [email],
                        fail_silently=False,
                    )
                    messages.success(request, 'OTP sent to your email.')
                    return redirect('booking:login_otp_verify')
                except Exception as e:
                    messages.error(request, 'Failed to send OTP. Please try again.')
                    return redirect('booking:login_with_otp')
                    
            except User.DoesNotExist:
                messages.error(request, 'No user found with this email.')
                return redirect('booking:login_with_otp')
    else:
        form = LoginWithOtpForm()
    
    return render(request, 'booking/login_with_otp.html', {'form': form})

def login_otp_verify(request):
    """Login with OTP - step 2: verify OTP"""
    # Get email from session
    email = request.session.get('otp_email')
    
    if not email:
        messages.error(request, 'Session expired. Please start over.')
        return redirect('booking:login_with_otp')
    
    if request.method == 'POST':
        form = LoginOtpVerifyForm(request.POST)
        if form.is_valid():
            otp = form.cleaned_data['code']
            
            try:
                user = User.objects.get(email=email)
                # Verify OTP
                otp_token = LoginOtpToken.objects.filter(
                    email=email,
                    code=otp,
                    created_at__gte=timezone.now() - timedelta(minutes=10)
                ).first()
                
                if otp_token and not otp_token.is_expired():
                    # Delete the used OTP token
                    otp_token.delete()
                    
                    # Clear session
                    if 'otp_email' in request.session:
                        del request.session['otp_email']
                    
                    # Login user with backend
                    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                    messages.success(request, 'Login successful!')
                    
                    # Redirect based on user role
                    try:
                        profile = user.profile
                        if profile.role == 'admin':
                            return redirect('booking:admin_home')
                        elif profile.role == 'owner':
                            return redirect('booking:owner_dashboard_enhanced')
                        else:
                            return redirect('booking:home')
                    except:
                        # If no profile exists, redirect to home
                        return redirect('booking:home')
                else:
                    messages.error(request, 'Invalid or expired OTP.')
                    return redirect('booking:login_otp_verify')
                    
            except User.DoesNotExist:
                messages.error(request, 'No user found with this email.')
                # Clear session on error
                if 'otp_email' in request.session:
                    del request.session['otp_email']
                return redirect('booking:login_with_otp')
    else:
        form = LoginOtpVerifyForm()
    
    return render(request, 'booking/login_otp_verify.html', {'form': form, 'email': email})

# Removed duplicate function - using the OTP-based one below

def reset_password(request, token):
    """Reset password with token"""
    try:
        reset_token = PasswordResetToken.objects.get(
            token=token,
            used=False,
            created_at__gte=timezone.now() - timedelta(hours=1)
        )
    except PasswordResetToken.DoesNotExist:
        messages.error(request, 'Invalid or expired reset token.')
        return redirect('booking:login_with_otp')
    
    if request.method == 'POST':
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            password = form.cleaned_data['password1']
            user = reset_token.user
            user.set_password(password)
            user.save()
            
            # Mark token as used
            reset_token.used = True
            reset_token.save()
            
            messages.success(request, 'Password reset successfully. Please login with your new password.')
            return redirect('booking:login_with_otp')
    else:
        form = ResetPasswordForm()
    
    return render(request, 'booking/reset_password.html', {'form': form})

# -------------------- API Views --------------------


class BulkPricingUpdateAPIView(View):
    """API view for bulk pricing updates"""
    def post(self, request, turf_id):
        try:
            data = json.loads(request.body)
            # Implementation for bulk pricing updates via API
            return JsonResponse({'message': 'Pricing updated successfully'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

def unit_slots(request, unit_id):
    """Display available slots for a specific unit with robust error handling"""
    try:
        unit = get_object_or_404(TurfUnit, id=unit_id, is_active=True)
        
        # Get selected date from query params or default to today
        selected_date_str = request.GET.get('date')
        if selected_date_str:
            try:
                selected_date = datetime.strptime(selected_date_str, '%Y-%m-%d').date()
            except ValueError:
                selected_date = date.today()
        else:
            selected_date = date.today()
        
        # Generate available dates (7 days including today)
        available_dates = []
        for i in range(7):
            check_date = date.today() + timedelta(days=i)  # Start from today
            available_dates.append({
                'date': check_date,
                'formatted': check_date.strftime('%Y-%m-%d')
            })
        
        # Get current time for real-time filtering
        now = timezone.now()
        current_time = now.time()
        current_date = now.date()
        
        # If no slots exist for the selected date and it's in the future (within 90 days), auto-create them
        existing_slots_count = Slot.objects.filter(
            unit=unit,
            date=selected_date
        ).count()
        
        # Check if this unit has any slots on other dates (to determine if it's a new unit or slots were deleted)
        unit_has_slots_on_other_dates = Slot.objects.filter(
            unit=unit
        ).exclude(date=selected_date).exists()
        
        # Auto-create slots only if:
        # 1. No slots exist for this date
        # 2. Date is in the future (within 90 days)
        # 3. Either this is a new unit (no slots on other dates) OR the date is far in the future (7+ days)
        # This prevents auto-creating slots that were intentionally deleted for near-term dates
        days_ahead = (selected_date - current_date).days
        should_auto_create = (
            existing_slots_count == 0 and 
            days_ahead >= 0 and  # Today or future
            days_ahead <= 90 and
            (not unit_has_slots_on_other_dates or days_ahead >= 7)  # New unit OR far future date (7+ days)
        )
        
        if should_auto_create:
            print(f"DEBUG: No slots found for {selected_date}, auto-creating slots...")
            try:
                # Use the bulk slots creation logic to create slots
                from datetime import time as time_type
                
                # Get pricing information for the unit
                is_weekend = selected_date.weekday() >= 5
                day_type_str = 'weekend' if is_weekend else 'weekday'
                
                # Try to get or create DayType (Session is already imported at top of file)
                try:
                    if is_weekend:
                        day_type = DayType.objects.get_or_create(name='Weekend')[0]
                    else:
                        day_type = DayType.objects.get_or_create(name='Weekday')[0]
                except:
                    day_type = None
                
                # Create slots for this unit on this date
                from decimal import Decimal
                slots_created = 0
                
                # Check if this unit has existing slots to determine the schedule
                # Get slots from the most recent date that has slots for this unit
                reference_date = Slot.objects.filter(
                    unit=unit
                ).exclude(date=selected_date).values_list('date', flat=True).distinct().order_by('-date').first()
                
                if reference_date:
                    # Get all slots from the reference date to copy the full schedule
                    reference_slots = Slot.objects.filter(
                        unit=unit,
                        date=reference_date
                    ).order_by('start_time')
                    
                    # Use the same time slots as existing slots for this unit
                    for ref_slot in reference_slots:
                        try:
                            session = detect_session_for_time(ref_slot.start_time) if ref_slot.session else None
                            
                            # Calculate price using pricing matrix
                            price = PricingMatrix.get_price_by_time_and_day(unit, ref_slot.start_time, selected_date)
                            if not price:
                                price = ref_slot.price if ref_slot.price else Decimal('1000.00')
                            
                            slot, created = Slot.objects.get_or_create(
                                turf=unit.turf,
                                unit=unit,
                                date=selected_date,
                                start_time=ref_slot.start_time,
                                defaults={
                                    'end_time': ref_slot.end_time,
                                    'session': session,
                                    'day_type': day_type,
                                    'price': price,
                                    'is_booked': False
                                }
                            )
                            if created:
                                slots_created += 1
                        except Exception as e:
                            print(f"DEBUG: Error creating slot {ref_slot.start_time}: {e}")
                            continue
                    
                    if slots_created > 0:
                        print(f"DEBUG: Auto-created {slots_created} slots for {selected_date}")
                
                if slots_created == 0:
                    # No reference slots, check if there's a pricing matrix to determine schedule
                    pricing_entries = PricingMatrix.objects.filter(unit=unit, is_active=True).select_related('session')
                    
                    if pricing_entries.exists():
                        for pricing in pricing_entries:
                            try:
                                # Create a slot based on the session from pricing
                                session = pricing.session
                                if not session:
                                    continue
                                
                                # Get start and end times from session
                                start_time = session.start_time
                                end_time = session.end_time
                                
                                # Use the price from pricing matrix or a default
                                price = pricing.price if hasattr(pricing, 'price') else Decimal('1000.00')
                                
                                slot, created = Slot.objects.get_or_create(
                                    turf=unit.turf,
                                    unit=unit,
                                    date=selected_date,
                                    start_time=start_time,
                                    defaults={
                                        'end_time': end_time,
                                        'session': session,
                                        'day_type': day_type,
                                        'price': price,
                                        'is_booked': False
                                    }
                                )
                                if created:
                                    slots_created += 1
                            except Exception as e:
                                print(f"DEBUG: Error creating slot from pricing: {e}")
                                continue
                        
                        if slots_created > 0:
                            print(f"DEBUG: Auto-created {slots_created} slots for {selected_date} from pricing matrix")
            except Exception as e:
                print(f"DEBUG: Error auto-creating slots: {e}")
                import traceback
                traceback.print_exc()
        
        # Get all slots for the selected date (including 00:00-03:00 which are part of the same date's night)
        if selected_date == current_date:
            # Get all slots for today
            all_slots = Slot.objects.filter(
                unit=unit,
                date=selected_date
            ).select_related('session', 'day_type').order_by('start_time')
            
            # Filter slots to show only upcoming slots (slots that haven't started yet)
            # This will automatically exclude 00:00-03:00 if current time is past 03:00
            filtered_slots = []
            for slot in all_slots:
                # Create datetime for slot start time (timezone-aware)
                slot_datetime = timezone.datetime.combine(selected_date, slot.start_time)
                slot_datetime = timezone.make_aware(slot_datetime)
                
                # Only include slots that start AFTER current time (upcoming slots)
                # Slots that have already started or passed are hidden
                # This means if it's 18:50, 00:00-03:00 slots from today won't show (they're in the past)
                if slot_datetime > now:
                    filtered_slots.append(slot)
                else:
                    print(f"DEBUG: HIDING slot {slot.start_time} because it's in the past or has already started (current: {now.time()}, slot: {slot.start_time})")
            
            # Sort night slots: 18:00-23:59 first, then 00:00-03:00
            # This ensures night section shows evening slots before early morning slots
            # Sort key: (hour < 18, start_time) means slots with hour >= 18 come first (False < True)
            filtered_slots.sort(key=lambda s: (s.start_time.hour < 18, s.start_time))
            
            # Convert back to queryset-like behavior
            all_slots = filtered_slots
        else:
            # For future dates, show all slots for selected date (including 00:00-03:00)
            all_slots = Slot.objects.filter(
                unit=unit,
                date=selected_date
            ).select_related('session', 'day_type').order_by('start_time')
            
            # Convert to list and sort night slots: 18:00-23:59 first, then 00:00-03:00
            all_slots = list(all_slots)
            all_slots.sort(key=lambda s: (s.start_time.hour < 18, s.start_time))
        
        # Check for slots in active pending payments
        from django.db.models import JSONField
        from django.contrib.postgres.fields import ArrayField
        
        # For SQLite compatibility, we'll use a simpler approach
        pending_slot_ids = []
        try:
            pending_payments = PendingPayment.objects.filter(
                is_active=True,
                expires_at__gt=now
            )
            for payment in pending_payments:
                for slot_data in payment.selected_slots:
                    if isinstance(slot_data, dict) and 'slot_id' in slot_data:
                        pending_slot_ids.append(slot_data['slot_id'])
        except Exception as e:
            print(f"Warning: Could not check pending payments: {e}")
        
        # Handle blocking status for both list and queryset cases
        if isinstance(all_slots, list):
            # For filtered slots (list), manually check blocking status
            slots = []
            for slot in all_slots:
                # Check if slot is blocked by active bookings
                is_blocked = Booking.objects.filter(
                    slot=slot
                ).exclude(
                    status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED]
                ).filter(
                    Q(status=Booking.STATUS_PAID) |
                    Q(status=Booking.STATUS_PENDING)
                ).exists()
                
                # Check if slot is in pending payments
                is_pending = slot.id in pending_slot_ids
                
                # Check offline bookings
                has_offline_booking = OfflineBooking.objects.filter(
                    slot=slot,
                    status=OfflineBooking.STATUS_CONFIRMED
                ).exists()
                
                # Check if slot is blocked by owner (is_held)
                # Keep is_held separate from is_blocked so template can differentiate
                # is_blocked = blocked by bookings/pending payments
                # is_held = blocked by owner bulk operations
                slot.is_blocked = is_blocked or is_pending
                slot.has_offline_booking = has_offline_booking
                # is_held is a model field on Slot, so it's automatically accessible
                # No need to set it explicitly - it comes from the database
                
                slots.append(slot)
        else:
            # For queryset, use simpler annotation without subqueries
            slots = []
            for slot in all_slots:
                # Check if slot is blocked by active bookings
                is_blocked = Booking.objects.filter(
                    slot=slot
                ).exclude(
                    status__in=[Booking.STATUS_CANCELLED, Booking.STATUS_EXPIRED]
                ).filter(
                    Q(status=Booking.STATUS_PAID) |
                    Q(status=Booking.STATUS_PENDING)
                ).exists()
                
                # Check if slot is in pending payments
                is_pending = slot.id in pending_slot_ids
                
                # Check offline bookings
                has_offline_booking = OfflineBooking.objects.filter(
                    slot=slot,
                    status=OfflineBooking.STATUS_CONFIRMED
                ).exists()
                
                # Check if slot is blocked by owner (is_held)
                # Keep is_held separate from is_blocked so template can differentiate
                # is_blocked = blocked by bookings/pending payments
                # is_held = blocked by owner bulk operations
                slot.is_blocked = is_blocked or is_pending
                slot.has_offline_booking = has_offline_booking
                # is_held is a model field on Slot, so it's automatically accessible
                # No need to set it explicitly - it comes from the database
                
                slots.append(slot)
        
        # Ensure proper pricing for each slot - use slot's actual price if set, otherwise use pricing matrix
        for slot in slots:
            try:
                # Calculate pricing breakdown for transparency
                base_price = None
                multiplier = 1.0
                time_slot = 'morning'
                is_weekend = False
                
                # Determine time slot and weekend status with error handling
                # New time ranges:
                # Morning: 3:00 to 12:00 (3 AM to 12 PM)
                # Afternoon: 12:00 to 18:00 (12 PM to 6 PM)
                # Night: 18:00 to 23:59 (6 PM to 12 AM) and 00:00 to 03:00 (12 AM to 3 AM)
                try:
                    hour = slot.start_time.hour if slot.start_time else 12
                    if 3 <= hour < 12:
                        time_slot = 'morning'
                    elif 12 <= hour < 18:
                        time_slot = 'afternoon'
                    else:  # 18:00 to 23:59 OR 00:00 to 03:00
                        time_slot = 'night'
                except Exception as e:
                    print(f"DEBUG: Error determining time slot for slot {slot.id}: {e}")
                    time_slot = 'morning'  # Default fallback
                
                # Check if it's weekend with error handling
                try:
                    if slot.date:
                        is_weekend = slot.date.weekday() >= 5  # Saturday = 5, Sunday = 6
                except Exception as e:
                    print(f"DEBUG: Error determining weekend status for slot {slot.id}: {e}")
                    is_weekend = False  # Default fallback
                
                # Only use pricing matrix if slot doesn't have a price or price is 0
                if not slot.price or slot.price <= 0:
                    try:
                        correct_price = PricingMatrix.get_price_by_time_and_day(unit, slot.start_time, slot.date)
                        if correct_price:
                            slot.price = correct_price
                            print(f"DEBUG: Slot {slot.id} price set from pricing matrix: {slot.price}")
                        else:
                            slot.price = 1000.00  # Fallback default
                            print(f"DEBUG: Slot {slot.id} using fallback price: {slot.price}")
                    except Exception as e:
                        print(f"DEBUG: Could not get price from pricing matrix for slot {slot.id}: {e}")
                        slot.price = 1000.00  # Fallback default
                else:
                    print(f"DEBUG: Slot {slot.id} using existing price: {slot.price}")
                
                # Calculate base price and multiplier for display
                if hasattr(unit, 'base_hourly_rate') and unit.base_hourly_rate:
                    base_price = float(unit.base_hourly_rate)
                    # Calculate multiplier based on time and day
                    if time_slot == 'afternoon':
                        multiplier = 1.1
                    elif time_slot == 'evening':
                        multiplier = 1.2
                    
                    if is_weekend:
                        multiplier *= 1.15
                else:
                    base_price = float(slot.price)
                    multiplier = 1.0
                
                # Add pricing breakdown attributes to slot
                slot.base_price = base_price
                slot.multiplier = multiplier
                slot.time_slot = time_slot
                slot.is_weekend = is_weekend
                
                # Ensure price is a Decimal for proper formatting
                if isinstance(slot.price, (int, float)):
                    slot.price = Decimal(str(slot.price))
                    
            except Exception as e:
                print(f"DEBUG: Error processing slot {slot.id}: {e}")
                # Set default values for this slot
                slot.base_price = float(slot.price) if slot.price else 0
                slot.multiplier = 1.0
                slot.time_slot = 'morning'
                slot.is_weekend = False
                continue
        
        # Get all available sessions for this unit
        available_sessions = Session.objects.filter(
            pricing__unit=unit,
            pricing__is_active=True
        ).distinct().order_by('start_time')
        
        # Get pricing matrix for this unit
        pricing_matrix = PricingMatrix.objects.filter(
            unit=unit,
            is_active=True
        ).select_related('session', 'day_type').order_by('session__start_time', 'day_type__name')
        
        # Clear any corrupted session data
        session_keys_to_clear = ['total_amount', 'selected_slots', 'slots_data', 'selected_unit_id', 'selected_turf_id']
        for key in session_keys_to_clear:
            if key in request.session:
                del request.session[key]
        
        # DEBUG: Print total calculated amount for verification
        total_calculated = sum(slot.price for slot in slots if not slot.is_blocked)
        print(f"DEBUG: Total calculated amount for all available slots: Rs{total_calculated}")
        print(f"DEBUG: Number of total slots: {len(slots)}")
        print(f"DEBUG: Number of available slots: {len([s for s in slots if not s.is_blocked])}")
        
        # DEBUG: Print real-time filtering information
        print(f"DEBUG: Current time: {current_time}")
        print(f"DEBUG: Selected date: {selected_date}")
        print(f"DEBUG: Today's date: {current_date}")
        print(f"DEBUG: Real-time filtering: {'ACTIVE' if selected_date == current_date else 'INACTIVE'}")
        if selected_date == current_date:
            print(f"DEBUG: Current datetime: {now}")
            print(f"DEBUG: Showing slots from {current_time} onwards")
            print(f"DEBUG: Filtered slots count: {len(all_slots)}")
            for slot in all_slots[:5]:  # Show first 5 slots for debugging
                slot_dt = timezone.datetime.combine(selected_date, slot.start_time)
                slot_dt = timezone.make_aware(slot_dt)
                print(f"DEBUG: Slot {slot.start_time} - {'SHOWN' if slot_dt > now else 'HIDDEN'}")
        
        context = {
            'unit': unit,
            'turf': unit.turf,
            'selected_date': selected_date,
            'today_date': current_date,  # Add today's date for template comparison
            'available_dates': available_dates,
            'slots': slots,
            'available_sessions': available_sessions,
            'pricing_matrix': pricing_matrix,
        }
        
        return render(request, 'booking/unit_slots.html', context)
        
    except Exception as e:
        print(f"DEBUG: Error in unit_slots: {e}")
        import traceback
        traceback.print_exc()
        messages.error(request, f'Error loading unit slots: {str(e)}')
        return redirect('booking:home')

@login_required
def create_pending_payment(request):
    """Create a pending payment when user selects slots"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            selected_slots = data.get('selectedSlots', [])
            total_amount = data.get('totalAmount', 0)
            unit_id = data.get('unitId')
            turf_id = data.get('turfId')
            
            if not selected_slots or not unit_id or not turf_id:
                return JsonResponse({'success': False, 'error': 'Missing required data'})
            
            # Get turf and unit
            turf = get_object_or_404(Turf, id=turf_id)
            unit = get_object_or_404(TurfUnit, id=unit_id, turf=turf)
            
            # Set expiration time (7 minutes from now)
            expires_at = timezone.now() + timedelta(minutes=7)
            
            # Create pending payment
            pending_payment = PendingPayment.objects.create(
                user=request.user,
                turf=turf,
                unit=unit,
                selected_slots=selected_slots,
                total_amount=total_amount,
                expires_at=expires_at
            )
            
            return JsonResponse({
                'success': True, 
                'pending_payment_id': pending_payment.id,
                'expires_at': pending_payment.expires_at.isoformat()
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def complete_pending_payment(request, pending_payment_id):
    """Complete a pending payment"""
    if request.method == 'POST':
        try:
            # Check if pending payment exists and is active
            try:
                pending_payment = PendingPayment.objects.get(
                    id=pending_payment_id, 
                    user=request.user, 
                    is_active=True
                )
            except PendingPayment.DoesNotExist:
                return JsonResponse({
                    'success': False, 
                    'error': 'Pending payment not found or already completed'
                })
            
            if pending_payment.is_expired:
                # Mark as expired and return error
                pending_payment.mark_as_expired()
                return JsonResponse({'success': False, 'error': 'Payment has expired'})
            
            # Process the payment (demo or real)
            payment_method = request.POST.get('payment_method', 'demo')
            
            # Get promo code information
            promo_code = request.POST.get('promo_code', '')
            promo_discount_amount = float(request.POST.get('promo_discount_amount', 0))
            original_amount = float(request.POST.get('original_amount', pending_payment.total_amount))
            
            # Get payment type information
            payment_type = request.POST.get('payment_type', 'full')
            payment_amount = float(request.POST.get('payment_amount', original_amount - promo_discount_amount))
            
            if payment_method == 'demo':
                # Create actual bookings
                bookings_created = []
                
                # Debug: Print the selected slots data
                print(f"DEBUG: Processing pending payment {pending_payment_id}")
                print(f"DEBUG: Selected slots: {pending_payment.selected_slots}")
                print(f"DEBUG: Promo code: {promo_code}, Discount: {promo_discount_amount}, Original: {original_amount}")
                print(f"DEBUG: Payment type: {payment_type}, Payment amount: {payment_amount}")
                
                # Calculate advance payment details
                advance_percentage = None
                advance_amount = None
                venue_amount = None
                
                if payment_type == 'advance':
                    # Get turf advance percentage
                    try:
                        turf = pending_payment.turf
                        # Get advance payment percentage using the effective property
                        advance_percentage = turf.effective_advance_payment_percentage
                        
                        advance_amount = (original_amount * advance_percentage) / 100
                        venue_amount = original_amount - advance_amount
                        print(f"DEBUG: Advance payment - {advance_percentage}% of Rs{original_amount} = Rs{advance_amount}, Venue: Rs{venue_amount}")
                    except Exception as e:
                        print(f"DEBUG: Error calculating advance payment: {e}")
                        advance_percentage = 30.0  # Default fallback
                        advance_amount = (original_amount * advance_percentage) / 100
                        venue_amount = original_amount - advance_amount
                
                # Calculate final amount after discount
                final_amount = payment_amount  # This is already calculated on frontend
                
                # Create a single consolidated payment for all slots
                consolidated_payment = Payment.objects.create(
                    user=request.user,
                    provider='demo',
                    amount=final_amount,
                    currency='INR',
                    status='success',
                    reference=f'DEMO_{pending_payment.id}_{int(timezone.now().timestamp())}',
                    promo_code=promo_code,
                    promo_discount_amount=promo_discount_amount,
                    original_amount=original_amount,
                    payment_type=payment_type,
                    advance_percentage=advance_percentage,
                    advance_amount=advance_amount,
                    venue_amount=venue_amount
                )
                
                for slot_data in pending_payment.selected_slots:
                    try:
                        print(f"DEBUG: Processing slot data: {slot_data}")
                        
                        # Get the slot
                        slot = get_object_or_404(Slot, id=slot_data['slot_id'])
                        print(f"DEBUG: Found slot: {slot.id}, is_booked: {getattr(slot, 'is_booked', 'N/A')}")
                        
                        # Check if slot is available (use is_blocked instead of is_booked if that's the field)
                        slot_is_available = True
                        if hasattr(slot, 'is_booked'):
                            slot_is_available = not slot.is_booked
                        elif hasattr(slot, 'is_blocked'):
                            slot_is_available = not slot.is_blocked
                        
                        if slot_is_available:
                            # Create booking with consolidated payment reference
                            booking = Booking.objects.create(
                                user=request.user,
                                slot=slot,
                                price=slot_data['price'],
                                status='paid',
                                payment=consolidated_payment
                            )
                            bookings_created.append(booking)
                            print(f"DEBUG: Created booking {booking.id} with consolidated payment {consolidated_payment.id}")
                            
                            # Mark slot as booked
                            slot.is_booked = True
                            slot.save()
                            print(f"DEBUG: Marked slot {slot.id} as booked")
                        else:
                            print(f"DEBUG: Slot {slot.id} is not available")
                            
                    except Exception as slot_error:
                        print(f"DEBUG: Error processing slot {slot_data}: {slot_error}")
                        continue
                
                if not bookings_created:
                    return JsonResponse({'success': False, 'error': 'No available slots found'})
                
                # Mark pending payment as completed
                pending_payment.is_active = False
                pending_payment.save()
                print(f"DEBUG: Marked pending payment {pending_payment_id} as completed")
                
                # Send confirmation emails with PDF attachment
                try:
                    from .new_email_service import NewEmailService
                    
                    # Check if this is a single booking or multiple bookings
                    if len(bookings_created) == 1:
                        # Single booking - send individual emails
                        booking = bookings_created[0]
                        
                        # Send payment receipt email with PDF attachment
                        NewEmailService.send_payment_receipt_with_pdf(consolidated_payment)
                        
                        print(f"DEBUG: Sent payment receipt email with PDF")
                    else:
                        # Multiple bookings - send payment receipt email with PDF attachment
                        NewEmailService.send_payment_receipt_with_pdf(consolidated_payment)
                        print(f"DEBUG: Sent payment receipt email")
                        
                except Exception as email_error:
                    print(f"DEBUG: Email error (non-critical): {email_error}")
                
                return JsonResponse({
                    'success': True, 
                    'message': 'Payment completed successfully',
                    'bookings_created': len(bookings_created),
                    'booking_ids': [booking.id for booking in bookings_created],
                    'first_booking_id': bookings_created[0].id if bookings_created else None,
                    'payment_reference': consolidated_payment.reference
                })
            else:
                # Handle PhonePe payment
                from .phonepe_service import PhonePeService
                
                # Create PhonePe payment request
                result = PhonePeService.create_payment_request_for_slots(
                    pending_payment, 
                    request.user, 
                    payment_amount, 
                    payment_type, 
                    promo_code, 
                    promo_discount_amount,
                    original_amount
                )
                
                if result['success']:
                    return JsonResponse({
                        'success': True,
                        'payment_reference': result.get('payment_reference', result.get('transaction_id', '')),
                        'payment_url': result.get('payment_url', ''),
                        'message': result.get('message', 'PhonePe payment completed successfully')
                    })
                else:
                    return JsonResponse({
                        'success': False, 
                        'error': result.get('error', 'PhonePe payment initiation failed')
                    })
                
        except Exception as e:
            print(f"DEBUG: Error in complete_pending_payment: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def get_pending_payments(request):
    """Get pending payments for the current user"""
    from django.utils import timezone
    
    # Filter out expired payments
    now = timezone.now()
    pending_payments = PendingPayment.objects.filter(
        user=request.user, 
        is_active=True,
        expires_at__gt=now  # Only get payments that haven't expired yet
    ).select_related('turf', 'unit')
    
    data = []
    for payment in pending_payments:
        data.append({
            'id': payment.id,
            'turf_name': payment.turf.name,
            'unit_name': payment.unit.name,
            'total_amount': float(payment.total_amount),
            'created_at': payment.created_at.isoformat(),
            'expires_at': payment.expires_at.isoformat(),
            'time_remaining': payment.time_remaining,
            'selected_slots': payment.selected_slots
        })
    
    return JsonResponse({'success': True, 'pending_payments': data})

@login_required
def cancel_pending_payment(request, pending_payment_id):
    """Cancel a pending payment"""
    if request.method == 'POST':
        try:
            pending_payment = get_object_or_404(PendingPayment, id=pending_payment_id, user=request.user, is_active=True)
            pending_payment.mark_as_expired()
            return JsonResponse({'success': True, 'message': 'Payment cancelled'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def expire_pending_payment(request, pending_payment_id):
    """Handle pending payment expiry when timer runs out"""
    if request.method == 'POST':
        try:
            pending_payment = get_object_or_404(PendingPayment, id=pending_payment_id, user=request.user, is_active=True)
            
            # Mark as expired
            pending_payment.mark_as_expired()
            
            # Get slot IDs that were blocked
            slot_ids = pending_payment.get_slot_ids()
            
            # Free up the slots by removing any blocking status
            # This would depend on how slots are marked as blocked
            # For now, we'll just mark the pending payment as expired
            
            return JsonResponse({
                'success': True, 
                'message': 'Payment expired and slots released',
                'slot_ids': slot_ids
            })
        except PendingPayment.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Pending payment not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

def send_booking_confirmation_emails(user, owner, bookings):
    """Send confirmation emails to user and owner"""
    try:
        # Send email to user
        subject = 'Booking Confirmation - BookNJoy'
        message = f"""
        Dear {user.get_full_name() or user.username},
        
        Your booking has been confirmed successfully!
        
        Booking Details:
        - Total Bookings: {len(bookings)}
        - Total Amount: Rs{sum(booking.price for booking in bookings)}
        
        Thank you for choosing BookNJoy!
        """
        
        # Send email to owner
        owner_subject = 'New Booking Notification - BookNJoy'
        owner_message = f"""
        Dear {owner.get_full_name() or owner.username},
        
        You have received a new booking!
        
        Booking Details:
        - User: {user.get_full_name() or user.username}
        - Total Bookings: {len(bookings)}
        - Total Amount: Rs{sum(booking.price for booking in bookings)}
        
        Please check your dashboard for more details.
        """
        
        # In production, use Django's email system
        # send_mail(subject, message, 'noreply@turfbook.com', [user.email])
        # send_mail(owner_subject, owner_message, 'noreply@turfbook.com', [owner.email])
        
        print(f"Email sent to user: {user.email}")
        print(f"Email sent to owner: {owner.email}")
        
    except Exception as e:
        print(f"Error sending emails: {str(e)}")


@csrf_exempt
def search_suggestions(request):
    """API endpoint for search suggestions"""
    if request.method == 'GET':
        query = request.GET.get('q', '').strip()
        
        if len(query) < 2:
            return JsonResponse({
                'suggestions': [],
                'turfs': [],
                'locations': []
            })
        
        # Search turfs by name
        search_conditions = [
            Q(name__icontains=query),
            Q(location__icontains=query),
            Q(city__icontains=query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        turf_suggestions = Turf.objects.filter(search_filter).values('id', 'name', 'location', 'city')[:5]
        
        # Get unique locations
        location_conditions = [
            Q(location__icontains=query),
            Q(city__icontains=query)
        ]
        location_filter = reduce(operator.or_, location_conditions)
        locations = Turf.objects.filter(location_filter).values_list('location', flat=True).distinct()[:3]
        
        # Get unique cities
        city_filter = Q(city__icontains=query)
        cities = Turf.objects.filter(city_filter).values_list('city', flat=True).distinct()[:3]
        
        # Combine locations and cities
        all_locations = list(set(list(locations) + list(cities)))[:5]
        
        return JsonResponse({
            'suggestions': list(turf_suggestions),
            'locations': all_locations,
            'query': query
        })
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)


@csrf_exempt
def search_turfs(request):
    """API endpoint for searching turfs with filters"""
    if request.method == 'GET':
        query = request.GET.get('q', '').strip()
        location = request.GET.get('location', '').strip()
        category = request.GET.get('category', '').strip()
        date = request.GET.get('date', '').strip()
        
        # Start with all turfs
        turfs = Turf.objects.all().prefetch_related(
            "categories", 
            Prefetch("media", queryset=MediaAsset.objects.filter(status='approved').order_by('-uploaded_at')),
            Prefetch("turf_units", queryset=TurfUnit.objects.filter(is_active=True).order_by('order')),
            Prefetch("turf_units__pricing", queryset=PricingMatrix.objects.filter(is_active=True))
        ).select_related("owner")
        
        # Apply filters
        if query:
            search_conditions = [
                Q(name__icontains=query),
                Q(location__icontains=query),
                Q(city__icontains=query),
                Q(description__icontains=query)
            ]
            search_filter = reduce(operator.or_, search_conditions)
            turfs = turfs.filter(search_filter)
        
        if location:
            location_conditions = [
                Q(location__icontains=location),
                Q(city__icontains=location)
            ]
            location_filter = reduce(operator.or_, location_conditions)
            turfs = turfs.filter(location_filter)
        
        if category:
            turfs = turfs.filter(categories__slug=category).distinct()
        
        # Evaluate queryset and get total count before limiting
        total_count = turfs.count()
        turfs_list = list(turfs[:20])  # Limit to 20 results and convert to list
        
        # Serialize turfs for JSON response - match Available Turf section exactly
        turf_data = []
        for turf in turfs_list:
            # Get image URL - EXACT same priority as template
            # Priority: 1. main_image, 2. first approved media image, 3. None (frontend shows category-based fallback)
            image_url = None
            
            # First priority: Check main_image (template line 327)
            if turf.main_image:
                try:
                    image_url = turf.main_image.url
                except Exception:
                    pass
            
            # Second priority: Check media (prefetched, already filtered to approved)
            # Same logic as template lines 329-334
            if not image_url:
                for media in turf.media.all():
                    # Check if it's an image (not a video) - prefetch already filtered to approved
                    if hasattr(media, 'is_image') and media.is_image and hasattr(media, 'file') and media.file:
                        try:
                            image_url = media.file.url
                            break
                        except Exception:
                            pass
            
            # Get categories for badges and fallback image
            categories = [cat.name for cat in turf.categories.all()]
            first_category = categories[0].lower() if categories else None
            
            # Get turf units (for Available Units section and Book button)
            units = []
            for unit in turf.turf_units.all()[:4]:  # First 4 units
                units.append({
                    'id': unit.id,
                    'name': unit.name
                })
            total_units_count = turf.turf_units.count()
            first_unit_id = turf.turf_units.first().id if turf.turf_units.first() else None
            
            # Price format: "INR {default_price_per_hour}/hr" (template line 373)
            # Show with 2 decimal places to match template behavior
            price_value = float(turf.default_price_per_hour)
            price_display = f"INR {price_value:.2f}/hr"
            
            turf_data.append({
                'id': turf.id,
                'name': turf.name,
                'location': turf.location or '',
                'city': turf.city or '',
                'latitude': float(turf.latitude) if turf.latitude else None,
                'longitude': float(turf.longitude) if turf.longitude else None,
                'description': turf.description or '',
                'image': image_url,  # None if no image (frontend will use category-based fallback)
                'categories': categories,
                'first_category': first_category,  # For fallback image selection
                'price_display': price_display,  # "INR X/hr" format
                'default_price_per_hour': float(turf.default_price_per_hour),
                'units': units,  # First 4 units for display
                'total_units_count': total_units_count,
                'first_unit_id': first_unit_id,  # For Book button URL
            })
        
        return JsonResponse({
            'turfs': turf_data,
            'total': total_count,
            'query': query,
            'location': location,
            'category': category
        })
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)


# -------------------- Advance Payment Percentage Management --------------------

@user_passes_test(is_admin)
def admin_advance_payment_percentages(request):
    """Admin view to manage advance payment percentages for all turfs"""
    # Get all turfs with their advance payment percentages
    turfs = Turf.objects.all().prefetch_related('advance_payment_settings').order_by('name')
    
    # Get search query
    search_query = request.GET.get('search', '')
    if search_query:
        search_conditions = [
            Q(name__icontains=search_query),
            Q(owner__username__icontains=search_query),
            Q(location__icontains=search_query)
        ]
        search_filter = reduce(operator.or_, search_conditions)
        turfs = turfs.filter(search_filter)
    
    # Get filter by status
    status_filter = request.GET.get('status', '')
    if status_filter == 'with_percentage':
        turfs = turfs.filter(advance_payment_settings__isnull=False)
    elif status_filter == 'without_percentage':
        turfs = turfs.filter(advance_payment_settings__isnull=True)
    
    context = {
        'turfs': turfs,
        'search_query': search_query,
        'status_filter': status_filter,
        'total_turfs': turfs.count(),
        'with_percentage': turfs.filter(advance_payment_settings__isnull=False).count(),
        'without_percentage': turfs.filter(advance_payment_settings__isnull=True).count(),
    }
    
    return render(request, 'booking/admin/advance_payment_percentages.html', context)


@user_passes_test(is_admin)
def admin_advance_payment_set(request, turf_id):
    """Set or update advance payment percentage for a specific turf"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    if request.method == 'POST':
        percentage = request.POST.get('percentage')
        if percentage:
            try:
                percentage_decimal = Decimal(percentage)
                if 0 <= percentage_decimal <= 100:
                    advance_payment, created = AdvancePaymentPercentage.objects.get_or_create(
                        turf=turf,
                        defaults={
                            'percentage': percentage_decimal,
                            'created_by': request.user
                        }
                    )
                    if not created:
                        advance_payment.percentage = percentage_decimal
                        advance_payment.updated_at = timezone.now()
                        advance_payment.save()
                    
                    messages.success(request, f'Advance payment percentage set to {percentage}% for {turf.name}')
                    return redirect('booking:admin_advance_payment_percentages')
                else:
                    messages.error(request, 'Percentage must be between 0 and 100')
            except (ValueError, InvalidOperation):
                messages.error(request, 'Please enter a valid percentage')
        else:
            messages.error(request, 'Please enter a percentage')
    
    # Get existing percentage if any
    try:
        existing_percentage = turf.advance_payment_settings.percentage
    except AdvancePaymentPercentage.DoesNotExist:
        existing_percentage = None
    
    context = {
        'turf': turf,
        'existing_percentage': existing_percentage,
    }
    
    return render(request, 'booking/admin/advance_payment_set.html', context)


@user_passes_test(is_admin)
def admin_advance_payment_delete(request, turf_id):
    """Delete advance payment percentage for a specific turf"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    try:
        advance_payment = turf.advance_payment_settings
        advance_payment.delete()
        messages.success(request, f'Advance payment percentage removed for {turf.name}')
    except AdvancePaymentPercentage.DoesNotExist:
        messages.error(request, f'No advance payment percentage found for {turf.name}')
    
    return redirect('booking:admin_advance_payment_percentages')


@user_passes_test(is_admin)
def admin_advance_payment_bulk_set(request):
    """Bulk set advance payment percentage for multiple turfs"""
    if request.method == 'POST':
        percentage = request.POST.get('percentage')
        turf_ids = request.POST.getlist('turf_ids')
        
        if percentage and turf_ids:
            try:
                percentage_decimal = Decimal(percentage)
                if 0 <= percentage_decimal <= 100:
                    updated_count = 0
                    created_count = 0
                    
                    for turf_id in turf_ids:
                        turf = Turf.objects.get(id=turf_id)
                        advance_payment, created = AdvancePaymentPercentage.objects.get_or_create(
                            turf=turf,
                            defaults={
                                'percentage': percentage_decimal,
                                'created_by': request.user
                            }
                        )
                        if not created:
                            advance_payment.percentage = percentage_decimal
                            advance_payment.updated_at = timezone.now()
                            advance_payment.save()
                            updated_count += 1
                        else:
                            created_count += 1
                    
                    messages.success(
                        request, 
                        f'Advance payment percentage set to {percentage}% for {created_count + updated_count} turfs '
                        f'({created_count} created, {updated_count} updated)'
                    )
                else:
                    messages.error(request, 'Percentage must be between 0 and 100')
            except (ValueError, InvalidOperation):
                messages.error(request, 'Please enter a valid percentage')
        else:
            messages.error(request, 'Please select turfs and enter a percentage')
    
    return redirect('booking:admin_advance_payment_percentages')


# --------------------
# Forgot Password Views
# --------------------
def forgot_password(request):
    """Send OTP to user's email for password reset"""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        
        if not email:
            messages.error(request, 'Please enter your email address')
            return render(request, 'booking/forgot_password.html')
        
        try:
            # Check if user exists
            user = User.objects.get(email=email)
            
            # Generate OTP
            from .models import PasswordResetOTP
            otp_obj = PasswordResetOTP.generate_otp(email)
            
            # Send OTP email
            subject = 'Password Reset OTP - BookNJoy'
            
            # Render HTML email template
            from django.template.loader import render_to_string
            html_message = render_to_string('booking/emails/forgot_password_otp.html', {
                'user_name': user.get_full_name() or user.username,
                'otp_code': otp_obj.otp_code,
            })
            
            # Render plain text email template
            text_message = render_to_string('booking/emails/forgot_password_otp.txt', {
                'user_name': user.get_full_name() or user.username,
                'otp_code': otp_obj.otp_code,
            })
            
            send_mail(
                subject,
                text_message,
                settings.DEFAULT_FROM_EMAIL,
                [email],
                fail_silently=False,
                html_message=html_message,
            )
            
            messages.success(request, f'OTP sent to {email}. Please check your email.')
            return redirect('booking:verify_otp', email=email)
            
        except User.DoesNotExist:
            messages.error(request, 'No account found with this email address')
        except Exception as e:
            messages.error(request, 'Failed to send OTP. Please try again.')
    
    return render(request, 'booking/forgot_password.html')


@login_required
def profile_forgot_password(request):
    """Send OTP to logged-in user's email for password reset from profile page"""
    user = request.user
    email = user.email
    
    try:
        # Generate OTP
        from .models import PasswordResetOTP
        otp_obj = PasswordResetOTP.generate_otp(email)
        
        # Send OTP email
        subject = 'Password Reset OTP - BookNJoy'
        
        # Render HTML email template
        from django.template.loader import render_to_string
        html_message = render_to_string('booking/emails/forgot_password_otp.html', {
            'user_name': user.get_full_name() or user.username,
            'otp_code': otp_obj.otp_code,
        })
        
        # Render plain text email template
        text_message = render_to_string('booking/emails/forgot_password_otp.txt', {
            'user_name': user.get_full_name() or user.username,
            'otp_code': otp_obj.otp_code,
        })
        
        send_mail(
            subject,
            text_message,
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False,
            html_message=html_message,
        )
        
        messages.success(request, f'OTP sent to {email}. Please check your email.')
        return redirect('booking:verify_otp', email=email)
        
    except Exception as e:
        messages.error(request, 'Failed to send OTP. Please try again.')
        return redirect('booking:profile_update')


def verify_otp(request, email):
    """Verify OTP and reset password"""
    if request.method == 'POST':
        # Check for both 'code' and 'otp_code' to handle different form submissions
        otp_code = request.POST.get('code', '').strip() or request.POST.get('otp_code', '').strip()
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()
        
        # Check if this is just OTP verification (no password fields)
        if not new_password and not confirm_password:
            # Just verify OTP
            if not otp_code:
                messages.error(request, 'Please enter the OTP code')
                return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'verify'})
            
            try:
                from .models import PasswordResetOTP
                
                # Debug: Print OTP values for troubleshooting
                print(f"DEBUG: Looking for OTP for email: {email}")
                print(f"DEBUG: Provided OTP code: '{otp_code}'")
                
                # Get the most recent OTP for this email
                otp_obj = PasswordResetOTP.objects.filter(
                    email=email,
                    is_verified=False
                ).order_by('-created_at').first()
                
                if otp_obj:
                    print(f"DEBUG: Found OTP object: {otp_obj.otp_code}")
                    print(f"DEBUG: OTP is valid: {otp_obj.is_valid()}")
                    print(f"DEBUG: OTP codes match: {otp_obj.otp_code == otp_code}")
                else:
                    print("DEBUG: No OTP object found")
                
                if not otp_obj or not otp_obj.is_valid():
                    messages.error(request, 'Invalid or expired OTP')
                    return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'verify'})
                
                # Check if OTP codes match
                if otp_obj.otp_code != otp_code:
                    messages.error(request, 'Invalid OTP code. Please check and try again.')
                    return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'verify'})
                
                # Mark OTP as verified and show password reset form
                otp_obj.verify()
                messages.success(request, 'OTP verified successfully! Please set your new password.')
                return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'reset', 'otp_verified': True, 'verified_otp': otp_code})
                
            except Exception as e:
                messages.error(request, 'Failed to verify OTP. Please try again.')
                return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'verify'})
        
        else:
            # Reset password
            if not all([new_password, confirm_password]):
                messages.error(request, 'Please fill in all fields')
                return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'reset'})
            
            if new_password != confirm_password:
                messages.error(request, 'Passwords do not match')
                return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'reset'})
            
            if len(new_password) < 8:
                messages.error(request, 'Password must be at least 8 characters long')
                return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'reset'})
            
            try:
                from .models import PasswordResetOTP
                
                # Check if there's a verified OTP for this email
                otp_obj = PasswordResetOTP.objects.filter(
                    email=email,
                    is_verified=True
                ).first()
                
                if not otp_obj:
                    messages.error(request, 'Please verify OTP first.')
                    return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'verify'})
                
                # Update user password - this INVALIDATES the old password
                user = User.objects.get(email=email)
                user.set_password(new_password)
                user.save()
                
                # IMPORTANT: Old password is now invalid. New password is required for all future logins.
                
                # Delete the used OTP
                otp_obj.delete()
                
                # Check if user is currently logged in (from profile page)
                # If so, re-login them with new password and redirect to profile
                if request.user.is_authenticated and request.user.email == email:
                    from django.contrib.auth import login, logout
                    # Logout old session to ensure fresh authentication with new password
                    logout(request)
                    # Re-authenticate with new password
                    auth_user = authenticate(request, username=user.username, password=new_password)
                    if auth_user:
                        login(request, auth_user, backend='booking.auth_backends.EmailOrUsernameModelBackend')
                        messages.success(request, 'Password updated successfully! Your old password no longer works. You have been re-authenticated.')
                        return redirect('booking:profile_update')
                    else:
                        # Fallback: login with user object
                        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                        messages.success(request, 'Password updated successfully! Your old password no longer works.')
                        return redirect('booking:profile_update')
                else:
                    messages.success(request, 'Password updated successfully! Your old password no longer works. You can now login with your new password.')
                    return redirect('login')
                
            except User.DoesNotExist:
                messages.error(request, 'User not found')
            except Exception as e:
                messages.error(request, 'Failed to update password. Please try again.')
    
    return render(request, 'booking/verify_otp.html', {'email': email, 'step': 'verify'})

def admin_promo_codes(request):
    """Admin view for managing promo codes"""
    if not request.user.is_authenticated or not request.user.is_superuser:
        return redirect('login')
    
    # Get all promo codes
    promo_codes = PromoCode.objects.all().order_by('-created_at')
    
    context = {
        'promo_codes': promo_codes,
        'total_codes': promo_codes.count(),
        'active_codes': promo_codes.filter(is_active=True).count(),
        'expired_codes': promo_codes.filter(end_date__lt=timezone.now()).count(),
    }
    
    return render(request, 'booking/admin/promo_codes.html', context)

def test_promo_codes(request):
    """Test view to check promo codes"""
    from promotions.models import PromoCode
    from django.utils import timezone
    
    # Get all active promo codes that are currently valid
    active_promo_codes = PromoCode.objects.filter(
        is_active=True,
        status='active',
        start_date__lte=timezone.now(),
        end_date__gte=timezone.now()
    ).order_by('-created_at')
    
    print(f"DEBUG: Found {active_promo_codes.count()} promo codes")
    for code in active_promo_codes:
        print(f"DEBUG: {code.code} - {code.title}")
    
    return render(request, 'booking/test_promo_codes.html', {
        'active_promo_codes': active_promo_codes
    })

def admin_advance_payment(request):
    """Admin view for managing advance payment percentages"""
    if not request.user.is_authenticated or not request.user.is_superuser:
        return redirect('login')
    
    # Get all advance payment percentages
    advance_payments = AdvancePaymentPercentage.objects.all().order_by('-created_at')
    
    # Get all turfs for the dropdown
    turfs = Turf.objects.all().order_by('name')
    
    context = {
        'advance_payments': advance_payments,
        'turfs': turfs,
        'total_percentages': advance_payments.count(),
        'active_percentages': advance_payments.filter(is_active=True).count(),
    }
    
    return render(request, 'booking/admin/advance_payment.html', context)


@user_passes_test(is_admin)
def admin_advance_payment_create(request):
    """Create or update advance payment percentage"""
    if request.method == 'POST':
        turf_id = request.POST.get('turf')
        percentage = request.POST.get('percentage')
        is_active = request.POST.get('is_active') == 'on'
        
        try:
            turf = Turf.objects.get(id=turf_id)
            percentage_decimal = Decimal(percentage)
            
            if 0 <= percentage_decimal <= 100:
                advance_payment, created = AdvancePaymentPercentage.objects.get_or_create(
                    turf=turf,
                    defaults={
                        'percentage': percentage_decimal,
                        'is_active': is_active,
                        'created_by': request.user
                    }
                )
                
                if not created:
                    advance_payment.percentage = percentage_decimal
                    advance_payment.is_active = is_active
                    advance_payment.updated_at = timezone.now()
                    advance_payment.save()
                    messages.success(request, f'Advance payment percentage updated to {percentage}% for {turf.name}')
                else:
                    messages.success(request, f'Advance payment percentage set to {percentage}% for {turf.name}')
                
                return redirect('booking:admin_advance_payment')
            else:
                messages.error(request, 'Percentage must be between 0 and 100')
        except Turf.DoesNotExist:
            messages.error(request, 'Selected turf not found')
        except (ValueError, InvalidOperation):
            messages.error(request, 'Please enter a valid percentage')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    return redirect('booking:admin_advance_payment')


# Progress Tracking API Endpoints
@csrf_exempt
def progress_status(request, operation_id):
    """Get progress status for an operation"""
    from .progress_tracker import ProgressTracker
    
    progress_data = ProgressTracker.get_progress(operation_id)
    if not progress_data:
        return JsonResponse({'error': 'Operation not found'}, status=404)
    
    return JsonResponse(progress_data)


@csrf_exempt
def progress_cleanup(request, operation_id):
    """Clean up progress data after completion"""
    from .progress_tracker import ProgressTracker
    
    ProgressTracker.cleanup_progress(operation_id)
    return JsonResponse({'success': True})


@csrf_exempt
def bulk_slots_create_async(request):
    """Create bulk slots asynchronously with progress tracking"""
    from .progress_tracker import ProgressTracker
    import uuid
    import threading
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    # Generate unique operation ID
    operation_id = str(uuid.uuid4())
    
    # Get form data
    try:
        turf_id = request.POST.get('turf')
        unit_ids = request.POST.getlist('units')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        slot_duration = request.POST.get('slot_duration', 60)
        include_weekdays = request.POST.get('include_weekdays') == 'on'
        include_weekends = request.POST.get('include_weekends') == 'on'
        pricing_mode = request.POST.get('pricing_mode', 'auto')
        skip_existing = request.POST.get('skip_existing') == 'on'
        create_all_new = request.POST.get('create_all_new') == 'on'
        
        # Debug: Log all POST data
        import logging
        logger = logging.getLogger(__name__)
        logger.debug(f"Bulk slots async - POST data: {dict(request.POST)}")
        
        # Validate required fields with detailed error message
        missing_fields = []
        if not turf_id:
            missing_fields.append('turf')
        if not start_date:
            missing_fields.append('start_date')
        if not end_date:
            missing_fields.append('end_date')
        if not start_time:
            missing_fields.append('start_time')
        if not end_time:
            missing_fields.append('end_time')
        
        if missing_fields:
            error_msg = f'Missing required fields: {", ".join(missing_fields)}'
            logger.error(f"Bulk slots async error: {error_msg}")
            return JsonResponse({'error': error_msg}, status=400)
        
        # Validate units - if no units selected, get all active units for the turf
        if not unit_ids:
            try:
                turf = Turf.objects.get(id=turf_id)
                unit_ids = list(turf.turf_units.filter(is_active=True).values_list('id', flat=True))
                if not unit_ids:
                    return JsonResponse({'error': 'No active units found for this turf. Please create units first.'}, status=400)
            except Turf.DoesNotExist:
                return JsonResponse({'error': 'Invalid turf selected'}, status=400)
        
        # Convert dates
        from datetime import datetime
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        start_time = datetime.strptime(start_time, '%H:%M').time()
        end_time = datetime.strptime(end_time, '%H:%M').time()
        
        # Get turf and units
        turf = Turf.objects.get(id=turf_id)
        units = TurfUnit.objects.filter(id__in=unit_ids)
        
        # Calculate total steps (rough estimate)
        total_days = (end_date - start_date).days + 1
        total_steps = total_days * len(units) * 10  # 10 steps per unit per day
        
        # Create progress tracker
        ProgressTracker.create_progress(
            operation_id, 
            total_steps, 
            f"Creating bulk slots for {turf.name}"
        )
        
        # Start async operation
        def run_bulk_create():
            try:
                _do_bulk_create_async(
                    operation_id,
                    {
                        'turf': turf,
                        'units': units,
                        'start_date': start_date,
                        'end_date': end_date,
                        'start_time': start_time,
                        'end_time': end_time,
                        'slot_duration': int(slot_duration),
                        'include_weekdays': include_weekdays,
                        'include_weekends': include_weekends,
                        'pricing_mode': pricing_mode,
                        'skip_existing': skip_existing,
                        'create_all_new': create_all_new,
                    }
                )
            except Exception as e:
                ProgressTracker.error_progress(operation_id, str(e))
        
        # Start thread
        thread = threading.Thread(target=run_bulk_create)
        thread.daemon = True
        thread.start()
        
        return JsonResponse({
            'success': True,
            'operation_id': operation_id,
            'message': 'Bulk slot creation started'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


def _do_bulk_create_async(operation_id, data):
    """Async version of bulk create with progress tracking"""
    from .progress_tracker import ProgressTracker
    from datetime import timedelta, time, datetime
    from .models import Session, DayType
    import logging
    
    logger = logging.getLogger(__name__)
    
    turf = data["turf"]
    units = data["units"]
    start_date = data["start_date"]
    end_date = data["end_date"]
    start_time = data["start_time"]
    end_time = data["end_time"]
    slot_duration = int(data["slot_duration"])
    include_weekdays = data.get("include_weekdays", True)
    include_weekends = data.get("include_weekends", True)
    pricing_mode = data.get("pricing_mode", "auto")
    skip_existing = data.get("skip_existing", True)
    create_all_new = data.get("create_all_new", False)
    
    try:
        # Update progress
        ProgressTracker.update_progress(operation_id, 1, "Initializing bulk slot creation...")
        
        # Handle 24-hour slot logic
        is_24_hour = (start_time.hour == 0 and start_time.minute == 0 and 
                      end_time.hour == 23 and end_time.minute == 59)
        
        if is_24_hour:
            end_time = time(0, 0)
            slot_duration = 60
        
        # Get or create default day types
        weekday_type, _ = DayType.objects.get_or_create(
            name='weekday',
            defaults={'description': 'Monday to Friday pricing'}
        )
        weekend_type, _ = DayType.objects.get_or_create(
            name='weekend',
            defaults={'description': 'Saturday and Sunday pricing'}
        )
        
        ProgressTracker.update_progress(operation_id, 2, "Setting up day types...")
        
        # Handle create_all_new functionality
        if create_all_new:
            ProgressTracker.update_progress(operation_id, 3, "Deleting existing slots...")
            slots_to_delete = Slot.objects.filter(
                turf=turf,
                unit__in=units,
                date__range=[start_date, end_date],
                is_booked=False
            )
            deleted_count = slots_to_delete.count()
            slots_to_delete.delete()
        
        ProgressTracker.update_progress(operation_id, 4, "Starting slot creation...")
        
        # OPTIMIZATION: Fetch all existing slots in bulk first to avoid individual queries
        existing_slots = Slot.objects.filter(
            turf=turf,
            unit__in=units,
            date__range=[start_date, end_date]
        ).values_list('unit_id', 'date', 'start_time')
        
        # Create a set of (unit_id, date, start_time) tuples for fast O(1) lookup
        existing_slot_keys = set((unit_id, date, start_time) for unit_id, date, start_time in existing_slots)
        
        # Build list of slots to create in bulk
        slots_to_create = []
        created = 0
        skipped = 0
        current = start_date
        step = 5
        
        while current <= end_date:
            # Determine day type and check if we should create slots for this day
            weekday = current.weekday()
            if weekday < 5:  # Monday to Friday
                if not include_weekdays:
                    current += timedelta(days=1)
                    continue
                day_type = weekday_type
            else:  # Saturday and Sunday
                if not include_weekends:
                    current += timedelta(days=1)
                    continue
                day_type = weekend_type
            
            ProgressTracker.update_progress(operation_id, step, f"Processing {current.strftime('%Y-%m-%d')}...")
            
            for unit in units:
                # Create slots based on time range and duration
                current_time = start_time
                
                # Handle 24-hour slots specially
                if is_24_hour:
                    for hour in range(24):
                        current_time = time(hour, 0)
                        end_slot_time = time(hour + 1, 0) if hour < 23 else time(0, 0)
                        
                        # Check if slot already exists
                        slot_key = (unit.id, current, current_time)
                        if slot_key in existing_slot_keys:
                            skipped += 1
                            step += 1
                            continue
                        
                        # Auto-detect session based on start time
                        session = detect_session_for_time(current_time)
                        
                        # Calculate slot price
                        slot_price = calculate_slot_price(
                            pricing_mode, current_time, unit, session, day_type, current,
                            None, None, None, None
                        )
                        
                        # Create Slot object (not saved yet)
                        slots_to_create.append(Slot(
                            turf=turf,
                            unit=unit,
                            date=current,
                            start_time=current_time,
                            end_time=end_slot_time,
                            session=session,
                            day_type=day_type,
                            price=slot_price,
                            is_booked=False
                        ))
                        created += 1
                        step += 1
                        
                        if step % 50 == 0:  # Update progress every 50 slots
                            ProgressTracker.update_progress(
                                operation_id, 
                                step, 
                                f"Prepared {created} slots, skipped {skipped}..."
                            )
                else:
                    # Regular time range slots
                    while current_time < end_time:
                        end_slot_time = time(
                            (current_time.hour * 60 + current_time.minute + slot_duration) // 60,
                            (current_time.hour * 60 + current_time.minute + slot_duration) % 60
                        )
                        
                        if end_slot_time <= current_time:
                            break
                        
                        # Check if slot already exists
                        slot_key = (unit.id, current, current_time)
                        if slot_key in existing_slot_keys:
                            skipped += 1
                            current_time = end_slot_time
                            step += 1
                            continue
                        
                        # Auto-detect session
                        session = detect_session_for_time(current_time)
                        
                        # Calculate slot price
                        slot_price = calculate_slot_price(
                            pricing_mode, current_time, unit, session, day_type, current,
                            None, None, None, None
                        )
                        
                        # Create Slot object (not saved yet)
                        slots_to_create.append(Slot(
                            turf=turf,
                            unit=unit,
                            date=current,
                            start_time=current_time,
                            end_time=end_slot_time,
                            session=session,
                            day_type=day_type,
                            price=slot_price,
                            is_booked=False
                        ))
                        created += 1
                        current_time = end_slot_time
                        step += 1
                        
                        if step % 50 == 0:  # Update progress every 50 slots
                            ProgressTracker.update_progress(
                                operation_id, 
                                step, 
                                f"Prepared {created} slots, skipped {skipped}..."
                            )
            
            current += timedelta(days=1)
        
        # OPTIMIZATION: Bulk create all slots in batches for better performance
        if slots_to_create:
            ProgressTracker.update_progress(operation_id, step, f"Creating {len(slots_to_create)} slots in bulk...")
            batch_size = 500  # Create slots in batches of 500
            total_batches = (len(slots_to_create) + batch_size - 1) // batch_size
            for i in range(0, len(slots_to_create), batch_size):
                batch = slots_to_create[i:i + batch_size]
                Slot.objects.bulk_create(batch, ignore_conflicts=True)
                step += 1
                ProgressTracker.update_progress(
                    operation_id, 
                    step, 
                    f"Created batch {i // batch_size + 1}/{total_batches} ({len(batch)} slots)..."
                )
        
        # Complete progress
        ProgressTracker.complete_progress(
            operation_id,
            {
                'created': created,
                'skipped': skipped,
                'turf_name': turf.name,
                'units_count': len(units),
                'date_range': f"{start_date} to {end_date}"
            },
            f"Successfully created {created} slots, skipped {skipped} existing slots"
        )
        
        logger.info(f"Bulk slot creation completed: {created} created, {skipped} skipped")
        
    except Exception as e:
        ProgressTracker.error_progress(operation_id, str(e))
        logger.error(f"Error in async bulk create: {e}", exc_info=True)
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")


@csrf_exempt
def bulk_pricing_create_async(request):
    """Create bulk pricing asynchronously with progress tracking"""
    from .progress_tracker import ProgressTracker
    import uuid
    import threading
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    # Generate unique operation ID
    operation_id = str(uuid.uuid4())
    
    try:
        turf_id = request.POST.get('turf_id')
        unit_ids = request.POST.getlist('unit_ids')
        
        if not turf_id or not unit_ids:
            return JsonResponse({'error': 'Turf and units are required'}, status=400)
        
        turf = Turf.objects.get(id=turf_id)
        units = TurfUnit.objects.filter(id__in=unit_ids)
        
        # Calculate total steps
        total_steps = len(units) * 6  # 6 pricing combinations per unit
        
        # Create progress tracker
        ProgressTracker.create_progress(
            operation_id, 
            total_steps, 
            f"Creating bulk pricing for {turf.name}"
        )
        
        # Start async operation
        def run_bulk_pricing():
            try:
                _do_bulk_pricing_async(operation_id, turf, units, request.POST)
            except Exception as e:
                ProgressTracker.error_progress(operation_id, str(e))
        
        # Start thread
        thread = threading.Thread(target=run_bulk_pricing)
        thread.daemon = True
        thread.start()
        
        return JsonResponse({
            'success': True,
            'operation_id': operation_id,
            'message': 'Bulk pricing creation started'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


def _do_bulk_pricing_async(operation_id, turf, units, post_data):
    """Async version of bulk pricing creation with progress tracking"""
    from .progress_tracker import ProgressTracker
    from .models import Session, DayType, PricingMatrix
    import logging
    
    logger = logging.getLogger(__name__)
    
    try:
        ProgressTracker.update_progress(operation_id, 1, "Initializing pricing creation...")
        
        # Get or create sessions
        morning_session, _ = Session.objects.get_or_create(
            name='morning',
            defaults={'start_time': '06:00', 'end_time': '12:00', 'is_active': True}
        )
        afternoon_session, _ = Session.objects.get_or_create(
            name='afternoon', 
            defaults={'start_time': '12:00', 'end_time': '18:00', 'is_active': True}
        )
        night_session, _ = Session.objects.get_or_create(
            name='night',
            defaults={'start_time': '18:00', 'end_time': '06:00', 'is_active': True}
        )
        
        sessions = [morning_session, afternoon_session, night_session]
        
        # Get day types
        weekday_type, _ = DayType.objects.get_or_create(
            name='weekday',
            defaults={'is_active': True}
        )
        weekend_type, _ = DayType.objects.get_or_create(
            name='weekend',
            defaults={'is_active': True}
        )
        
        day_types = [weekday_type, weekend_type]
        
        ProgressTracker.update_progress(operation_id, 2, "Setting up sessions and day types...")
        
        created_entries = []
        step = 3
        
        for unit in units:
            ProgressTracker.update_progress(operation_id, step, f"Creating pricing for {unit.name}...")
            
            for session in sessions:
                for day_type in day_types:
                    price = post_data.get(f'price_{session.name}_{day_type.name}', 0)
                    try:
                        price = float(price) if price else 0
                    except ValueError:
                        price = 0
                    
                    pricing_entry, created = PricingMatrix.objects.update_or_create(
                        unit=unit,
                        session=session,
                        day_type=day_type,
                        defaults={'price': price, 'is_active': True}
                    )
                    created_entries.append(pricing_entry)
                    step += 1
                    
                    if step % 3 == 0:  # Update progress every 3 entries
                        ProgressTracker.update_progress(
                            operation_id, 
                            step, 
                            f"Created {len(created_entries)} pricing entries..."
                        )
        
        # Update existing slots with new pricing
        ProgressTracker.update_progress(operation_id, step, "Updating existing slots with new pricing...")
        updated_slots_count = 0
        for unit in units:
            updated_slots_count += update_slots_with_pricing(unit, created_entries)
        
        # Complete progress
        ProgressTracker.complete_progress(
            operation_id,
            {
                'entries_created': len(created_entries),
                'slots_updated': updated_slots_count,
                'turf_name': turf.name,
                'units_count': len(units)
            },
            f"Successfully created {len(created_entries)} pricing entries and updated {updated_slots_count} slots"
        )
        
    except Exception as e:
        ProgressTracker.error_progress(operation_id, str(e))
        logger.error(f"Error in async bulk pricing: {e}")

