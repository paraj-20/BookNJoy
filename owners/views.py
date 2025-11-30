from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import cache_page, never_cache
from django.views.decorators.vary import vary_on_headers
from django.conf import settings
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.urls import reverse
from django.http import JsonResponse
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.db import models
from users.models import User
from owners.models import OwnerRequest
from django.utils import timezone
import json
import logging

logger = logging.getLogger(__name__)


# Smart caching: No cache in DEBUG mode for instant updates, cache in production
if settings.DEBUG:
    # Development: No caching for instant template updates
    smart_cache = never_cache
else:
    # Production: Cache for 15 minutes
    smart_cache = cache_page(60 * 15)


@login_required
@never_cache
def owner_page(request):
    """Owner page after successful login"""
    # Check session flag for owner welcome notification (set during login)
    show_owner_welcome = request.session.pop('show_owner_welcome_notification', False)
    show_owner_security = request.session.pop('show_owner_security_notification', False)
    
    # Also check regular welcome notification (for compatibility)
    show_welcome = request.session.pop('show_welcome_notification', False)
    
    # If welcome was shown, mark session as modified
    if show_owner_welcome or show_owner_security or show_welcome:
        request.session.modified = True
    
    # Ensure session is saved to maintain synchronization across tabs
    request.session.modified = True
    
    # Render the same template as the home page for identical design and functionality
    return render(request, 'core/index.html', {
        'current_page': 'home',
        'show_welcome': show_welcome,
        'show_owner_welcome': show_owner_welcome,
        'show_owner_security': show_owner_security,
        'is_owner_page': True,  # Flag to identify this is the /owner/ page
        'user': request.user,  # Pass user object for display
    })


@smart_cache
@vary_on_headers('HX-Request')
def owner_index(request):
    """Owner homepage"""
    # Check session flag for logout notification (one-time only)
    show_logout_success = request.session.pop('show_logout_notification', False)
    if show_logout_success:
        request.session.modified = True
    
    return render(request, 'core/index.html', {
        'current_page': 'home',
        'show_logout_success': show_logout_success,
        'is_owner_page': True,
    })


@smart_cache
def owner_about(request):
    """Owner about page"""
    return render(request, 'core/index.html', {
        'current_page': 'about',
        'is_owner_page': True,
    })


@smart_cache
def owner_blog(request):
    """Owner blog page"""
    return render(request, 'core/index.html', {
        'current_page': 'blog',
        'is_owner_page': True,
    })


@smart_cache
def owner_service(request):
    """Owner service page"""
    return render(request, 'core/index.html', {
        'current_page': 'services',
        'is_owner_page': True,
    })


@smart_cache
def owner_contact(request):
    """Owner contact page"""
    return render(request, 'core/index.html', {
        'current_page': 'contact',
        'is_owner_page': True,
    })


@smart_cache
def owner_turfs(request):
    """Owner turfs page"""
    return render(request, 'core/index.html', {
        'current_page': 'turfs',
        'is_owner_page': True,
    })


@login_required
@never_cache
def owner_control_panel(request):
    """Owner control panel page"""
    return render(request, 'core/index.html', {
        'current_page': 'control-panel',
        'is_owner_page': True,
        'user': request.user,
    })


@login_required
@never_cache
def owner_users_owners(request):
    """Owner users and owners management page - Full page view"""
    return render(request, 'core/index.html', {
        'current_page': 'users-owners',
        'is_owner_page': True,
        'user': request.user,
    })


@login_required
@never_cache
def owner_owner_request(request):
    """Owner owner request page - Display all owner requests"""
    # Get all owner requests, ordered by newest first
    owner_requests = OwnerRequest.objects.all().order_by('-created_at')
    
    # Filter by status if provided
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        owner_requests = owner_requests.filter(status=status_filter)
    
    return render(request, 'core/index.html', {
        'current_page': 'owner-request',
        'is_owner_page': True,
        'user': request.user,
        'owner_requests': owner_requests,
        'status_filter': status_filter,
    })


@login_required
@never_cache
def owner_testing(request):
    """Owner testing page - Testing interface with 3x3 grid"""
    return render(request, 'core/index.html', {
        'current_page': 'testing',
        'is_owner_page': True,
        'user': request.user,
    })


def ensure_owner_has_default_turf_and_unit(owner):
    """
    Helper function to ensure an owner has a default turf and unit.
    Creates them if they don't exist, using owner's business details.
    """
    from core.models import Turf, Unit
    
    # Check if owner has any active turfs
    existing_turfs = Turf.objects.filter(owner=owner, is_active=True)
    
    if not existing_turfs.exists():
        # Create default turf using owner's business details
        business_address = f"{owner.business_address}, {owner.business_city}, {owner.business_zip_code}, {owner.business_country}"
        
        default_turf = Turf.objects.create(
            owner=owner,
            name=owner.business_name,
            description=owner.business_type or '',
            address=business_address,
            city=owner.business_city,
            state=owner.business_state,
            zip_code=owner.business_zip_code,
            country=owner.business_country,
            is_active=True,
            is_default=True,  # First turf is always default
        )
        
        # Create default unit for the turf
        default_unit = Unit.objects.create(
            turf=default_turf,
            name='Unit 1',
            description='Default unit',
            is_active=True,
            is_default=True,
        )
        
        logger.info(f"Created default turf and unit for owner: {owner.business_name}")
        return default_turf, default_unit
    else:
        # Check if any turf has a default unit
        for turf in existing_turfs:
            default_unit = Unit.objects.filter(turf=turf, is_default=True, is_active=True).first()
            if not default_unit:
                # Create default unit for the first turf
                default_unit = Unit.objects.create(
                    turf=turf,
                    name='Unit 1',
                    description='Default unit',
                    is_active=True,
                    is_default=True,
                )
                logger.info(f"Created default unit for turf: {turf.name}")
                return turf, default_unit
        
        # If we get here, owner has turfs and at least one has a default unit
        return existing_turfs.first(), None


@login_required
@never_cache
def owner_slots_management(request):
    """
    Owner slots management page - Role-based page for managing turf slots.
    Only the owner can access their own turf slots.
    """
    # Verify user is an owner
    if not hasattr(request.user, 'owner_profile'):
        from django.contrib import messages
        messages.error(request, 'You must be an owner to access this page.')
        return redirect('core:index')
    
    # Get the owner profile
    owner = request.user.owner_profile
    
    # Ensure owner has default turf and unit
    ensure_owner_has_default_turf_and_unit(owner)
    
    # Import Slot model
    from core.models import Slot
    
    # Get actual slot statistics
    slot_stats = {
        'total_slots': Slot.objects.filter(owner=owner).count(),
        'available_slots': Slot.objects.filter(owner=owner, status='available').count(),
        'booked_slots': Slot.objects.filter(owner=owner, status='booked').count(),
        'blocked_slots': Slot.objects.filter(owner=owner, status='blocked').count(),
    }
    
    return render(request, 'core/index.html', {
        'current_page': 'slots-management',
        'is_owner_page': True,
        'user': request.user,
        'owner': owner,
        'slot_stats': slot_stats,
    })


@login_required
@never_cache
def owner_manage_turf(request):
    """
    Owner manage turf page - Page for managing turf.
    Only the owner can access this page.
    """
    # Verify user is an owner
    if not hasattr(request.user, 'owner_profile'):
        from django.contrib import messages
        messages.error(request, 'You must be an owner to access this page.')
        return redirect('core:index')
    
    # Get the owner profile
    owner = request.user.owner_profile
    
    # Ensure owner has default turf and unit
    ensure_owner_has_default_turf_and_unit(owner)
    
    # Import Turf model
    from core.models import Turf
    
    # Get all active turfs for this owner
    turfs = Turf.objects.filter(owner=owner, is_active=True).order_by('name')
    
    return render(request, 'core/index.html', {
        'current_page': 'manage-turf',
        'is_owner_page': True,
        'user': request.user,
        'owner': owner,
        'turfs': turfs,
    })


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_test_owner_email(request):
    """Send test owner confirmation email"""
    try:
        # Parse JSON data
        data = json.loads(request.body)
        email = data.get('email', '').strip()
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        # Validate inputs
        if not email or not username or not password:
            return JsonResponse({
                'success': False,
                'error': 'Email, username, and password are required.'
            }, status=400)
        
        # Validate email format
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError
        try:
            validate_email(email)
        except ValidationError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid email address format.'
            }, status=400)
        
        # Render email template
        try:
            html_content = render_to_string('emails/owner_confirmation.html', {
                'username': username,
                'password': password,
            })
        except Exception as e:
            logger.error(f"Error rendering email template: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': f'Error rendering email template: {str(e)}'
            }, status=500)
        
        # Create plain text version
        text_content = strip_tags(html_content)
        
        # Send email
        subject = 'Welcome to BookNJoy - Owner Account Confirmation'
        from_email = settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@booknjoy.com'
        
        try:
            # Check if email password is configured
            if not settings.EMAIL_HOST_PASSWORD:
                logger.error("EMAIL_HOST_PASSWORD is not configured")
                return JsonResponse({
                    'success': False,
                    'error': 'Email password not configured. Please set EMAIL_HOST_PASSWORD in settings.py or as an environment variable. See settings.py for instructions on generating a Gmail App Password.'
                }, status=500)
            
            msg = EmailMultiAlternatives(subject, text_content, from_email, [email])
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            
            # Log success
            logger.info(f"Test email sent successfully to {email}")
            
            # Check email backend and provide appropriate message
            email_backend_info = ""
            if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
                email_backend_info = " (Note: In development mode, email is printed to console, not actually sent)"
            elif settings.EMAIL_BACKEND == 'django.core.mail.backends.filebased.EmailBackend':
                email_file_path = getattr(settings, 'EMAIL_FILE_PATH', 'emails')
                email_backend_info = f" (Email saved to: {email_file_path} directory)"
            # For SMTP backend, no additional info needed as email is actually sent
            
            return JsonResponse({
                'success': True,
                'message': f'Test email sent successfully to {email}!{email_backend_info}'
            })
        except Exception as e:
            logger.error(f"Error sending email to {email}: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': f'Failed to send email: {str(e)}'
            }, status=500)
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f"Unexpected error sending test email: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An unexpected error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_approve_owner_request(request, request_id):
    """Approve an owner request and create owner account"""
    try:
        # Get the owner request
        owner_request = OwnerRequest.objects.get(id=request_id, status='pending')
        
        # Parse JSON data
        try:
            data = json.loads(request.body)
            username = data.get('username', '').strip()
            password = data.get('password', '').strip()
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON data.'
            }, status=400)
        
        # Validate inputs
        if not username or not password:
            return JsonResponse({
                'success': False,
                'error': 'Username and password are required.'
            }, status=400)
        
        if len(username) < 3:
            return JsonResponse({
                'success': False,
                'error': 'Username must be at least 3 characters long.'
            }, status=400)
        
        if len(password) < 6:
            return JsonResponse({
                'success': False,
                'error': 'Password must be at least 6 characters long.'
            }, status=400)
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            return JsonResponse({
                'success': False,
                'error': 'Username already exists. Please choose a different username.'
            }, status=400)
        
        # Check if email already exists
        if User.objects.filter(email=owner_request.email_id).exists():
            return JsonResponse({
                'success': False,
                'error': 'Email already exists. Please use a different email.'
            }, status=400)
        
        # Create User with owner role
        user = User.objects.create_user(
            username=username,
            email=owner_request.email_id,
            password=password,
            role='owner',
            full_name=owner_request.full_name,
            phone=owner_request.owner_contact_number,
            is_active=True,
            is_verified=False,  # Will be verified by admin later if needed
            is_active_owner=True,  # Mark as active owner
        )
        
        # Import Owner model
        from owners.models import Owner
        
        # Create Owner profile with details from OwnerRequest
        # Build business address from area, city, pincode, country
        business_address = f"{owner_request.area}, {owner_request.city}, {owner_request.pincode}, {owner_request.country}"
        
        owner = Owner.objects.create(
            user=user,
            business_name=owner_request.turf_name,
            business_address=business_address,
            business_city=owner_request.city,
            business_state=owner_request.area,  # Using area as state
            business_zip_code=owner_request.pincode,
            business_country=owner_request.country,
            business_phone=owner_request.owner_contact_number,
            business_email=owner_request.email_id,
            business_type=owner_request.business_description[:100] if owner_request.business_description else '',  # Truncate if too long
            is_verified=False,  # Can be verified later
            is_active=True,
        )
        
        # Create default Turf for the owner
        from core.models import Turf, Unit
        
        default_turf = Turf.objects.create(
            owner=owner,
            name=owner_request.turf_name,
            description=owner_request.business_description or '',
            address=business_address,
            city=owner_request.city,
            state=owner_request.area,
            zip_code=owner_request.pincode,
            country=owner_request.country,
            is_active=True,
            is_default=True,  # First turf from owner form is always default
        )
        
        # Create default Unit for the turf
        default_unit = Unit.objects.create(
            turf=default_turf,
            name='Unit 1',
            description='Default unit',
            is_active=True,
            is_default=True,  # Mark as default unit
        )
        
        # Update OwnerRequest status
        owner_request.status = 'approved'
        owner_request.reviewed_by = request.user
        owner_request.reviewed_at = timezone.now()
        owner_request.save()
        
        logger.info(f"Owner account created: {user.username} for request {owner_request.id} with default turf and unit")
        
        return JsonResponse({
            'success': True,
            'message': f'Owner request for {owner_request.turf_name} has been approved and owner account created successfully.'
        })
    except OwnerRequest.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Owner request not found or already processed.'
        }, status=404)
    except Exception as e:
        logger.error(f"Error approving owner request: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred while approving the request: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_reject_owner_request(request, request_id):
    """Reject an owner request"""
    try:
        owner_request = OwnerRequest.objects.get(id=request_id, status='pending')
        rejection_reason = request.POST.get('rejection_reason', '').strip()
        
        owner_request.status = 'rejected'
        owner_request.reviewed_by = request.user
        owner_request.reviewed_at = timezone.now()
        owner_request.rejection_reason = rejection_reason
        owner_request.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Owner request for {owner_request.turf_name} has been rejected.'
        })
    except OwnerRequest.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Owner request not found or already processed.'
        }, status=404)
    except Exception as e:
        logger.error(f"Error rejecting owner request: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'An error occurred while rejecting the request.'
        }, status=500)


@login_required
@never_cache
def owner_users_owners_data(request):
    """API endpoint to get users and owners data (JSON)"""
    search_query = request.GET.get('search', '').strip()
    role_filter = request.GET.get('role', 'all')
    
    users = User.objects.all()
    
    # Apply search filter
    if search_query:
        users = users.filter(
            models.Q(username__icontains=search_query) |
            models.Q(email__icontains=search_query) |
            models.Q(full_name__icontains=search_query)
        )
    
    # Apply role filter
    if role_filter != 'all':
        users = users.filter(role=role_filter)
    
    users = users.order_by('-created_at')
    
    # Serialize users data
    users_data = []
    for user in users:
        users_data.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'full_name': user.full_name or '-',
            'role': user.get_role_display(),
            'phone': user.phone or '-',
            'is_active': user.is_active,
            'created_at': user.created_at.strftime('%Y-%m-%d %H:%M'),
        })
    
    return JsonResponse({'users': users_data})


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_delete_user(request, user_id):
    """Delete a user or owner"""
    user = get_object_or_404(User, id=user_id)
    
    # Prevent deleting the current owner user
    if user.id == request.user.id:
        return JsonResponse({'success': False, 'error': 'Cannot delete your own account'}, status=400)
    
    username = user.username
    user.delete()
    
    return JsonResponse({'success': True, 'message': f'User {username} deleted successfully'})


@smart_cache
def owner_home_partial(request):
    """HTMX endpoint for owner home section"""
    return render(request, 'core/partials/home.html')


@smart_cache
def owner_about_partial(request):
    """HTMX endpoint for owner about section"""
    return render(request, 'core/partials/about.html')


@smart_cache
def owner_services_partial(request):
    """HTMX endpoint for owner services section"""
    return render(request, 'core/partials/services.html')


@smart_cache
def owner_contact_partial(request):
    """HTMX endpoint for owner contact section"""
    return render(request, 'core/partials/contact.html')


@smart_cache
def owner_blog_partial(request):
    """HTMX endpoint for owner blog section"""
    return render(request, 'core/partials/blog.html')


@smart_cache
def owner_turfs_partial(request):
    """HTMX endpoint for owner turfs section"""
    return render(request, 'core/partials/turfs.html')


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_create_slots(request):
    """
    API endpoint to create slots for owner
    TODO: Replace with actual Slot model when created
    """
    try:
        import json
        data = json.loads(request.body)
        
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to create slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Validate required fields
        required_fields = ['selectedTurf', 'startDate', 'endDate', 'startTime', 'endTime', 'slotDuration']
        for field in required_fields:
            if not data.get(field):
                return JsonResponse({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }, status=400)
        
        # Validate weekdays/weekends
        if not data.get('weekdays') and not data.get('weekends'):
            return JsonResponse({
                'success': False,
                'error': 'Please select at least one day type (Weekdays or Weekends)'
            }, status=400)
        
        # Import required modules
        from datetime import datetime, timedelta, time
        from django.utils import timezone
        from core.models import Slot, Turf, Unit
        
        # Get turf
        try:
            turf = Turf.objects.get(id=data['selectedTurf'], owner=owner)
        except Turf.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Invalid turf selected.'
            }, status=400)
        
        # Get units - if selectedUnit is provided, use that unit; otherwise use all units for the turf
        selected_unit_id = data.get('selectedUnit')
        units_to_process = []
        
        if selected_unit_id:
            # Single unit selected
            try:
                unit = Unit.objects.get(id=selected_unit_id, turf=turf, is_active=True)
                units_to_process = [unit]
            except Unit.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid unit selected.'
                }, status=400)
        else:
            # All Units selected - get all active units for this turf
            units_to_process = list(Unit.objects.filter(turf=turf, is_active=True))
            if not units_to_process:
                return JsonResponse({
                    'success': False,
                    'error': 'No units found for this turf. Please add units first.'
                }, status=400)
        
        # Parse dates and times
        start_date = datetime.strptime(data['startDate'], '%Y-%m-%d').date()
        end_date = datetime.strptime(data['endDate'], '%Y-%m-%d').date()
        start_time = datetime.strptime(data['startTime'], '%H:%M').time()
        end_time = datetime.strptime(data['endTime'], '%H:%M').time()
        duration = float(data['slotDuration'])
        
        # Get current datetime for filtering past slots
        now = timezone.now()
        today = now.date()
        current_time = now.time()
        
        # Handle slot option (skip existing or delete existing)
        slot_option = data.get('slotOption', 'skip')
        if slot_option == 'delete':
            # Delete existing slots in the date range for all units
            for unit in units_to_process:
                Slot.objects.filter(
                    owner=owner,
                    turf=turf,
                    unit=unit,
                    date__gte=start_date,
                    date__lte=end_date
                ).delete()
        
        slots_created = 0
        
        # Process each unit
        for unit in units_to_process:
            current_date = start_date
            
            while current_date <= end_date:
                day_of_week = current_date.weekday()
                is_weekday = day_of_week < 5
                is_weekend = day_of_week >= 5
                
                if (is_weekday and data.get('weekdays')) or (is_weekend and data.get('weekends')):
                    # Determine effective start time (skip past slots if creating for today)
                    effective_start_time = start_time
                    if current_date == today:
                        # If start time is in the past, use current time rounded up to next slot
                        if start_time < current_time:
                            # Round current time up to next slot boundary
                            current_minutes = current_time.hour * 60 + current_time.minute
                            slot_minutes = int(duration * 60)
                            next_slot_minutes = ((current_minutes // slot_minutes) + 1) * slot_minutes
                            
                            if next_slot_minutes >= 1440:  # Next day
                                current_date += timedelta(days=1)
                                continue
                            
                            effective_start_time = time(
                                hour=next_slot_minutes // 60,
                                minute=next_slot_minutes % 60
                            )
                            
                            # If adjusted start time >= end time, skip this day
                            if effective_start_time >= end_time:
                                current_date += timedelta(days=1)
                                continue
                    
                    # Generate slots for this day starting from effective_start_time
                    current_slot_time = effective_start_time
                    while current_slot_time < end_time:
                        # Check if slot already exists (if skip option is selected)
                        if slot_option == 'skip':
                            existing_slot = Slot.objects.filter(
                                owner=owner,
                                turf=turf,
                                unit=unit,
                                date=current_date,
                                start_time=current_slot_time
                            ).first()
                            
                            if existing_slot:
                                # Skip this slot, move to next
                                slot_minutes = int(duration * 60)
                                current_minutes = current_slot_time.hour * 60 + current_slot_time.minute
                                next_minutes = current_minutes + slot_minutes
                                
                                if next_minutes >= 1440:  # Next day
                                    break
                                
                                current_slot_time = time(
                                    hour=next_minutes // 60,
                                    minute=next_minutes % 60
                                )
                                continue
                        
                        # Create slot
                        Slot.objects.create(
                            owner=owner,
                            turf=turf,
                            unit=unit,
                            date=current_date,
                            start_time=current_slot_time,
                            duration=duration,
                            price=0.00,  # Calculate based on pricing mode later
                            status='available',
                            pricing_mode=data.get('pricingMode', 'auto')
                        )
                        slots_created += 1
                        
                        # Increment time by duration
                        slot_minutes = int(duration * 60)
                        current_minutes = current_slot_time.hour * 60 + current_slot_time.minute
                        next_minutes = current_minutes + slot_minutes
                        
                        if next_minutes >= 1440:  # Next day
                            break
                        
                        current_slot_time = time(
                            hour=next_minutes // 60,
                            minute=next_minutes % 60
                        )
                current_date += timedelta(days=1)
        
        # Calculate updated stats
        total_slots = Slot.objects.filter(owner=owner).count()
        available_slots = Slot.objects.filter(owner=owner, status='available').count()
        booked_slots = Slot.objects.filter(owner=owner, status='booked').count()
        blocked_slots = Slot.objects.filter(owner=owner, status='blocked').count()
        
        return JsonResponse({
            'success': True,
            'message': f'Successfully created {slots_created} slots.',
            'stats': {
                'total_slots': total_slots,
                'available_slots': available_slots,
                'booked_slots': booked_slots,
                'blocked_slots': blocked_slots,
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f"Error creating slots: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_update_slot(request):
    """
    API endpoint to update a slot (start time, end time, price)
    """
    try:
        import json
        data = json.loads(request.body)
        
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to update slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Validate required fields
        slot_id = data.get('slotId')
        price = data.get('price')
        
        if not slot_id or price is None:
            return JsonResponse({
                'success': False,
                'error': 'Missing required fields: slotId, price'
            }, status=400)
        
        # Validate price
        try:
            price = float(price)
            if price < 0:
                return JsonResponse({
                    'success': False,
                    'error': 'Price must be a positive number'
                }, status=400)
        except (ValueError, TypeError):
            return JsonResponse({
                'success': False,
                'error': 'Invalid price format'
            }, status=400)
        
        # Import required modules
        from core.models import Slot
        
        # Get the slot
        try:
            slot = Slot.objects.get(id=slot_id, owner=owner)
        except Slot.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Slot not found or you do not have permission to edit it.'
            }, status=404)
        
        # Update slot price only
        slot.price = price
        slot.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Slot updated successfully!'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f"Error updating slot: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_update_slots_by_date_range(request):
    """
    API endpoint to update slots within a date range with a new price
    """
    try:
        data = json.loads(request.body)
        
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to update slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Validate required fields
        start_date_str = data.get('startDate')
        end_date_str = data.get('endDate')
        price = data.get('price')
        
        if not start_date_str or not end_date_str or price is None:
            return JsonResponse({
                'success': False,
                'error': 'Missing required fields: startDate, endDate, and price'
            }, status=400)
        
        # Parse dates
        from datetime import datetime
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid date format. Use YYYY-MM-DD format.'
            }, status=400)
        
        # Validate date range
        if start_date > end_date:
            return JsonResponse({
                'success': False,
                'error': 'Start date must be before or equal to end date.'
            }, status=400)
        
        # Validate price
        try:
            price = float(price)
            if price < 0:
                return JsonResponse({
                    'success': False,
                    'error': 'Price must be a positive number'
                }, status=400)
        except (ValueError, TypeError):
            return JsonResponse({
                'success': False,
                'error': 'Invalid price format'
            }, status=400)
        
        # Import Slot model
        from core.models import Slot
        
        # Update slots in the date range
        updated_count = Slot.objects.filter(
            owner=owner,
            date__gte=start_date,
            date__lte=end_date
        ).update(price=price)
        
        logger.info(f"Updated {updated_count} slot(s) in date range {start_date} to {end_date} with price {price} by owner {owner.business_name}")
        
        return JsonResponse({
            'success': True,
            'message': f'Successfully updated {updated_count} slot(s).',
            'updated_count': updated_count
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f"Error updating slots by date range: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_block_slots_by_date_range(request):
    """
    API endpoint to block slots within a date range
    Only available slots will be blocked (booked slots are not affected)
    """
    try:
        data = json.loads(request.body)
        
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to block slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Validate required fields
        start_date_str = data.get('startDate')
        end_date_str = data.get('endDate')
        
        if not start_date_str or not end_date_str:
            return JsonResponse({
                'success': False,
                'error': 'Missing required fields: startDate and endDate'
            }, status=400)
        
        # Parse dates
        from datetime import datetime
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid date format. Use YYYY-MM-DD format.'
            }, status=400)
        
        # Validate date range
        if start_date > end_date:
            return JsonResponse({
                'success': False,
                'error': 'Start date must be before or equal to end date.'
            }, status=400)
        
        # Import Slot model
        from core.models import Slot
        
        # Block only available slots in the date range (don't block already booked slots)
        blocked_count = Slot.objects.filter(
            owner=owner,
            date__gte=start_date,
            date__lte=end_date,
            status='available'  # Only block available slots
        ).update(status='blocked')
        
        # Get total slots in range for info
        total_slots_in_range = Slot.objects.filter(
            owner=owner,
            date__gte=start_date,
            date__lte=end_date
        ).count()
        
        booked_slots_in_range = Slot.objects.filter(
            owner=owner,
            date__gte=start_date,
            date__lte=end_date,
            status='booked'
        ).count()
        
        logger.info(f"Blocked {blocked_count} slot(s) in date range {start_date} to {end_date} by owner {owner.business_name}")
        
        message = f'Successfully blocked {blocked_count} slot(s).'
        if booked_slots_in_range > 0:
            message += f' {booked_slots_in_range} booked slot(s) were not affected.'
        
        return JsonResponse({
            'success': True,
            'message': message,
            'blocked_count': blocked_count,
            'total_slots_in_range': total_slots_in_range,
            'booked_slots_skipped': booked_slots_in_range
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f"Error blocking slots by date range: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_unblock_slots_by_date_range(request):
    """
    API endpoint to unblock slots within a date range
    Only blocked slots will be unblocked (available slots remain unchanged)
    """
    try:
        data = json.loads(request.body)
        
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to unblock slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Validate required fields
        start_date_str = data.get('startDate')
        end_date_str = data.get('endDate')
        
        if not start_date_str or not end_date_str:
            return JsonResponse({
                'success': False,
                'error': 'Missing required fields: startDate and endDate'
            }, status=400)
        
        # Parse dates
        from datetime import datetime
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid date format. Use YYYY-MM-DD format.'
            }, status=400)
        
        # Validate date range
        if start_date > end_date:
            return JsonResponse({
                'success': False,
                'error': 'Start date must be before or equal to end date.'
            }, status=400)
        
        # Import Slot model
        from core.models import Slot
        
        # Unblock only blocked slots in the date range
        unblocked_count = Slot.objects.filter(
            owner=owner,
            date__gte=start_date,
            date__lte=end_date,
            status='blocked'  # Only unblock blocked slots
        ).update(status='available')
        
        # Get total slots in range for info
        total_slots_in_range = Slot.objects.filter(
            owner=owner,
            date__gte=start_date,
            date__lte=end_date
        ).count()
        
        blocked_slots_in_range = Slot.objects.filter(
            owner=owner,
            date__gte=start_date,
            date__lte=end_date,
            status='blocked'
        ).count()
        
        logger.info(f"Unblocked {unblocked_count} slot(s) in date range {start_date} to {end_date} by owner {owner.business_name}")
        
        message = f'Successfully unblocked {unblocked_count} slot(s).'
        if blocked_slots_in_range > 0:
            message += f' {blocked_slots_in_range} slot(s) are still blocked (may have been blocked after selection).'
        
        return JsonResponse({
            'success': True,
            'message': message,
            'unblocked_count': unblocked_count,
            'total_slots_in_range': total_slots_in_range,
            'remaining_blocked': blocked_slots_in_range
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f"Error unblocking slots by date range: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_delete_slot(request):
    """
    API endpoint to delete a specific slot
    """
    try:
        import json
        data = json.loads(request.body)
        
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to delete slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Validate required fields
        slot_id = data.get('slotId')
        if not slot_id:
            return JsonResponse({
                'success': False,
                'error': 'Missing required field: slotId'
            }, status=400)
        
        # Import Slot model
        from core.models import Slot
        
        # Get the slot
        try:
            slot = Slot.objects.get(id=slot_id, owner=owner)
        except Slot.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Slot not found or you do not have permission to delete it.'
            }, status=404)
        
        # Delete the slot
        slot.delete()
        
        logger.info(f"Slot {slot_id} deleted by owner {owner.business_name}")
        
        return JsonResponse({
            'success': True,
            'message': 'Slot deleted successfully!'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f"Error deleting slot: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_delete_slots_by_date_range(request):
    """
    API endpoint to delete slots within a date range
    """
    try:
        data = json.loads(request.body)
        
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to delete slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Validate required fields
        start_date_str = data.get('startDate')
        end_date_str = data.get('endDate')
        
        if not start_date_str or not end_date_str:
            return JsonResponse({
                'success': False,
                'error': 'Missing required fields: startDate and endDate'
            }, status=400)
        
        # Parse dates
        from datetime import datetime
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid date format. Use YYYY-MM-DD format.'
            }, status=400)
        
        # Validate date range
        if start_date > end_date:
            return JsonResponse({
                'success': False,
                'error': 'Start date must be before or equal to end date.'
            }, status=400)
        
        # Import Slot model
        from core.models import Slot
        
        # Delete slots in the date range
        deleted_count = Slot.objects.filter(
            owner=owner,
            date__gte=start_date,
            date__lte=end_date
        ).delete()[0]
        
        logger.info(f"Deleted {deleted_count} slot(s) in date range {start_date} to {end_date} by owner {owner.business_name}")
        
        return JsonResponse({
            'success': True,
            'message': f'Successfully deleted {deleted_count} slot(s).',
            'deleted_count': deleted_count
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f"Error deleting slots by date range: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def owner_delete_expired_slots(request):
    """
    API endpoint to manually trigger deletion of expired slots for the current owner
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to delete expired slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Delete expired slots
        deleted_count = delete_expired_slots(owner=owner)
        
        logger.info(f"Deleted {deleted_count} expired slot(s) for owner {owner.business_name}")
        
        return JsonResponse({
            'success': True,
            'message': f'Deleted {deleted_count} expired slot(s).',
            'deleted_count': deleted_count
        })
        
    except Exception as e:
        logger.error(f"Error deleting expired slots: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
def owner_slots_stats(request):
    """
    API endpoint to get slot statistics for owner
    TODO: Replace with actual Slot model queries when created
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to view slot statistics.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Delete expired slots before calculating stats
        delete_expired_slots(owner=owner)
        
        # Import Slot model
        from core.models import Slot
        
        # Get actual slot statistics
        total_slots = Slot.objects.filter(owner=owner).count()
        available_slots = Slot.objects.filter(owner=owner, status='available').count()
        booked_slots = Slot.objects.filter(owner=owner, status='booked').count()
        blocked_slots = Slot.objects.filter(owner=owner, status='blocked').count()
        
        return JsonResponse({
            'success': True,
            'total_slots': total_slots,
            'available_slots': available_slots,
            'booked_slots': booked_slots,
            'blocked_slots': blocked_slots
        })
        
    except Exception as e:
        logger.error(f"Error fetching slot stats: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}',
            'total_slots': 0,
            'available_slots': 0,
            'booked_slots': 0,
            'blocked_slots': 0
        }, status=500)


def delete_expired_slots(owner=None):
    """
    Helper function to delete expired slots.
    A slot is expired if:
    - The date is in the past, OR
    - The date is today but the start time is less than or equal to current time (slot has already started/passed)
    """
    from django.utils import timezone
    from datetime import datetime
    from core.models import Slot
    import logging
    
    logger = logging.getLogger(__name__)
    
    now = timezone.now()
    today = now.date()
    current_time = now.time()
    
    # Build query
    if owner:
        slots_query = Slot.objects.filter(owner=owner)
    else:
        slots_query = Slot.objects.all()
    
    expired_slot_ids = []
    
    # Get all slots
    all_slots = slots_query.select_related('owner', 'turf', 'unit')
    
    for slot in all_slots:
        is_expired = False
        
        # Check if date is in the past
        if slot.date < today:
            is_expired = True
            logger.debug(f"Slot {slot.id} expired: date {slot.date} is in the past (today: {today})")
        # Check if date is today but start time is in the past or equal to current time
        elif slot.date == today:
            # If start time is less than or equal to current time, the slot has already started/passed
            # Convert to datetime for accurate comparison
            slot_datetime = datetime.combine(slot.date, slot.start_time)
            current_datetime = datetime.combine(today, current_time)
            
            if slot_datetime <= current_datetime:
                is_expired = True
                logger.debug(f"Slot {slot.id} expired: start time {slot.start_time} <= current time {current_time} on {today}")
        
        if is_expired:
            expired_slot_ids.append(slot.id)
    
    # Delete expired slots
    if expired_slot_ids:
        deleted_count = Slot.objects.filter(id__in=expired_slot_ids).delete()[0]
        logger.info(f"Deleted {deleted_count} expired slot(s)" + (f" for owner {owner.business_name}" if owner else ""))
        return deleted_count
    
    return 0


@login_required
@never_cache
def owner_slots_list(request):
    """
    API endpoint to get list of slots for owner
    Automatically deletes expired slots before returning the list
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to view slots.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Delete expired slots for this owner before fetching the list
        deleted_count = delete_expired_slots(owner=owner)
        if deleted_count > 0:
            logger.info(f"Deleted {deleted_count} expired slot(s) for owner {owner.business_name}")
        
        # Get filter parameters
        unit_filter = request.GET.get('unit', '')
        date_from = request.GET.get('dateFrom', '')
        date_to = request.GET.get('dateTo', '')
        status_filter = request.GET.get('status', 'all')
        
        # Import Slot model
        from core.models import Slot
        
        # Build query
        slots_query = Slot.objects.filter(owner=owner)
        
        # Apply filters
        if unit_filter:
            try:
                unit_id = int(unit_filter)
                slots_query = slots_query.filter(unit_id=unit_id)
            except (ValueError, TypeError):
                pass
        
        if date_from:
            try:
                from datetime import datetime
                date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
                slots_query = slots_query.filter(date__gte=date_from_obj)
            except (ValueError, TypeError):
                pass
        
        if date_to:
            try:
                from datetime import datetime
                date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
                slots_query = slots_query.filter(date__lte=date_to_obj)
            except (ValueError, TypeError):
                pass
        
        if status_filter != 'all':
            slots_query = slots_query.filter(status=status_filter)
        
        # Get slots ordered by date and time
        slots = slots_query.order_by('date', 'start_time')
        
        # Serialize slots with start and end time
        from datetime import datetime, timedelta
        
        slots_data = []
        for slot in slots:
            # Calculate end time from start time + duration
            start_datetime = datetime.combine(slot.date, slot.start_time)
            duration_timedelta = timedelta(hours=slot.duration)
            end_datetime = start_datetime + duration_timedelta
            end_time = end_datetime.time()
            
            slots_data.append({
                'id': slot.id,
                'turf': slot.turf.name,
                'unit': slot.unit.name if slot.unit else 'All Units',
                'date': slot.date.strftime('%Y-%m-%d'),
                'time': slot.start_time.strftime('%I:%M %p'),
                'end_time': end_time.strftime('%I:%M %p'),
                'duration': slot.duration,
                'price': f'₹{slot.price:.2f}',
                'status': slot.status
            })
        
        return JsonResponse({
            'success': True,
            'slots': slots_data
        })
        
    except Exception as e:
        logger.error(f"Error fetching slots list: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}',
            'slots': []
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_add_turf(request):
    """
    API endpoint to add a new turf for the owner
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to add turfs.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Get form data
        name = request.POST.get('name', '').strip()
        contact_no = request.POST.get('contact_no', '').strip()
        state = request.POST.get('state', '').strip()
        city = request.POST.get('city', '').strip()
        google_map_link = request.POST.get('google_map_link', '').strip()
        zip_code = request.POST.get('zip_code', '').strip()
        country = request.POST.get('country', 'India').strip() or 'India'
        description = request.POST.get('description', '').strip()
        
        # Validation
        if not name:
            return JsonResponse({
                'success': False,
                'error': 'Turf name is required.'
            }, status=400)
        
        if not city:
            return JsonResponse({
                'success': False,
                'error': 'City is required.'
            }, status=400)
        
        # Import Turf model
        from core.models import Turf, Unit
        
        # Create the turf
        turf = Turf.objects.create(
            owner=owner,
            name=name,
            description=description,
            city=city,
            state=state,
            zip_code=zip_code,
            country=country,
            google_map_link=google_map_link if google_map_link else None,
            is_active=True
        )
        
        # Handle photo upload - Django will automatically save to turfs/photos/ folder
        if 'photo' in request.FILES:
            turf.photo = request.FILES['photo']
            logger.info(f"Uploading turf photo for new turf: {turf.name}")
        
        # Save the turf (this will save the photo to media/turfs/photos/)
        turf.save()
        
        # Verify photo was saved correctly
        if turf.photo:
            import os
            try:
                photo_path = turf.photo.path
                if os.path.isfile(photo_path):
                    logger.info(f"Turf photo saved successfully to: {photo_path}")
                else:
                    logger.warning(f"Turf photo file not found at expected path: {photo_path}")
            except Exception as e:
                logger.warning(f"Could not verify turf photo path: {str(e)}")
        
        # Create a default unit for the new turf
        Unit.objects.create(
            turf=turf,
            name='Unit 1',
            description='Default unit',
            is_active=True,
            is_default=True
        )
        
        # Return created turf data
        photo_url = None
        if turf.photo:
            photo_url = turf.photo.url
        
        return JsonResponse({
            'success': True,
            'message': 'Turf added successfully!',
            'turf': {
                'id': turf.id,
                'name': turf.name,
                'description': turf.description,
                'address': turf.address,
                'city': turf.city,
                'state': turf.state,
                'zip_code': turf.zip_code,
                'country': turf.country,
                'google_map_link': turf.google_map_link if hasattr(turf, 'google_map_link') else None,
                'photo': photo_url,
                'is_default': turf.is_default if hasattr(turf, 'is_default') else False,
                'created_at': turf.created_at.strftime('%Y-%m-%d %H:%M'),
            }
        })
        
    except Exception as e:
        logger.error(f"Error adding turf: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_delete_turf(request):
    """
    API endpoint to delete a turf and all its associated data
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to delete turfs.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Get turf_id from request
        turf_id = request.POST.get('turf_id')
        if not turf_id:
            return JsonResponse({
                'success': False,
                'error': 'Turf ID is required.'
            }, status=400)
        
        # Import models
        from core.models import Turf, Unit, Slot
        
        # Get the turf
        try:
            turf = Turf.objects.get(id=turf_id, owner=owner)
        except Turf.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Turf not found or you do not have permission to delete it.'
            }, status=404)
        
        # Prevent deletion of default turf
        if turf.is_default:
            return JsonResponse({
                'success': False,
                'error': 'Cannot delete the default turf. The default turf is the first turf registered from the owner form.'
            }, status=400)
        
        # Delete all associated data
        # Delete all slots for this turf
        Slot.objects.filter(turf=turf).delete()
        
        # Delete all units for this turf
        Unit.objects.filter(turf=turf).delete()
        
        # Delete the turf photo if it exists
        if turf.photo:
            import os
            from django.conf import settings
            photo_path = turf.photo.path
            if os.path.isfile(photo_path):
                try:
                    os.remove(photo_path)
                except Exception as e:
                    logger.warning(f"Could not delete turf photo file {photo_path}: {str(e)}")
        
        # Delete the turf
        turf_name = turf.name
        turf.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Turf "{turf_name}" and all its associated data have been deleted successfully!'
        })
        
    except Exception as e:
        logger.error(f"Error deleting turf: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
def owner_turfs_api(request):
    """
    API endpoint to get list of turfs for the owner
    Returns all active turfs owned by the authenticated owner
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to view turfs.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Ensure owner has default turf and unit
        ensure_owner_has_default_turf_and_unit(owner)
        
        # Import Turf model
        from core.models import Turf
        
        # Get all active turfs for this owner, default turf first
        turfs = Turf.objects.filter(owner=owner, is_active=True).order_by('-is_default', 'name')
        
        # Serialize turfs
        turfs_data = []
        for turf in turfs:
            photo_url = None
            if hasattr(turf, 'photo') and turf.photo:
                photo_url = turf.photo.url
            
            turf_data = {
                'id': turf.id,
                'name': turf.name,
                'description': turf.description,
                'address': turf.address,
                'city': turf.city,
                'state': turf.state,
                'zip_code': turf.zip_code,
                'country': turf.country,
                'google_map_link': turf.google_map_link if hasattr(turf, 'google_map_link') else None,
                'photo': photo_url,
                'created_at': turf.created_at.strftime('%Y-%m-%d %H:%M'),
            }
            turfs_data.append(turf_data)
        
        return JsonResponse({
            'success': True,
            'turfs': turfs_data
        })
        
    except Exception as e:
        logger.error(f"Error fetching turfs: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}',
            'turfs': []
        }, status=500)


@login_required
@never_cache
def owner_search_turfs(request):
    """
    API endpoint to search turfs for the owner
    Searches across name, description, address, city, state, zip_code, country
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to search turfs.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Get search query from request
        search_query = request.GET.get('q', '').strip()
        
        # Import Turf model
        from core.models import Turf
        from django.db import models
        
        # Get all active turfs for this owner
        turfs_query = Turf.objects.filter(owner=owner, is_active=True)
        
        # If search query provided, filter turfs
        if search_query:
            turfs_query = turfs_query.filter(
                models.Q(name__icontains=search_query) |
                models.Q(description__icontains=search_query) |
                models.Q(address__icontains=search_query) |
                models.Q(city__icontains=search_query) |
                models.Q(state__icontains=search_query) |
                models.Q(zip_code__icontains=search_query) |
                models.Q(country__icontains=search_query)
            )
        
        # Order by default first, then name
        turfs = turfs_query.order_by('-is_default', 'name')
        
        # Serialize turfs
        turfs_data = []
        for turf in turfs:
            photo_url = None
            if hasattr(turf, 'photo') and turf.photo:
                photo_url = turf.photo.url
            
            turf_data = {
                'id': turf.id,
                'name': turf.name,
                'description': turf.description,
                'address': turf.address,
                'city': turf.city,
                'state': turf.state,
                'zip_code': turf.zip_code,
                'country': turf.country,
                'google_map_link': turf.google_map_link if hasattr(turf, 'google_map_link') else None,
                'photo': photo_url,
                'is_default': turf.is_default if hasattr(turf, 'is_default') else False,
                'created_at': turf.created_at.strftime('%Y-%m-%d %H:%M'),
            }
            turfs_data.append(turf_data)
        
        return JsonResponse({
            'success': True,
            'turfs': turfs_data,
            'count': len(turfs_data)
        })
        
    except Exception as e:
        logger.error(f"Error searching turfs: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}',
            'turfs': [],
            'count': 0
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_update_turf(request):
    """
    API endpoint to update turf details
    Updates: name, state (area), city, google_map_link, zip_code (pincode), description, photo
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to update turfs.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Get turf_id from request
        turf_id = request.POST.get('turf_id')
        if not turf_id:
            return JsonResponse({
                'success': False,
                'error': 'Turf ID is required.'
            }, status=400)
        
        # Import Turf model
        from core.models import Turf
        
        # Get the turf
        try:
            turf = Turf.objects.get(id=turf_id, owner=owner)
        except Turf.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Turf not found or you do not have permission to edit it.'
            }, status=404)
        
        # Update fields (all optional - update if field is present in POST)
        # This allows clearing fields by sending empty strings
        if 'name' in request.POST:
            name_value = request.POST.get('name', '').strip()
            if name_value:  # Only update if not empty (name is required field)
                turf.name = name_value
        if 'state' in request.POST:
            turf.state = request.POST.get('state', '').strip()
        if 'city' in request.POST:
            turf.city = request.POST.get('city', '').strip()
        if 'google_map_link' in request.POST:
            google_map_link = request.POST.get('google_map_link', '').strip()
            turf.google_map_link = google_map_link if google_map_link else None
        if 'zip_code' in request.POST:
            turf.zip_code = request.POST.get('zip_code', '').strip()
        if 'description' in request.POST:
            turf.description = request.POST.get('description', '').strip()
        
        # Handle photo upload - delete old photo if new one is uploaded
        if 'photo' in request.FILES:
            # Delete old photo file if it exists
            if turf.photo:
                import os
                from django.conf import settings
                try:
                    old_photo_path = turf.photo.path
                    # Delete the file from filesystem
                    if os.path.isfile(old_photo_path):
                        os.remove(old_photo_path)
                        logger.info(f"Deleted old turf photo: {old_photo_path}")
                except Exception as e:
                    logger.warning(f"Could not delete old photo file: {str(e)}")
            
            # Set new photo - Django will automatically save to turfs/photos/ folder
            turf.photo = request.FILES['photo']
            logger.info(f"Uploading new turf photo for turf ID {turf.id}")
        
        # Save the turf (this will save the photo to media/turfs/photos/)
        turf.save()
        
        # Verify photo was saved correctly
        if turf.photo:
            try:
                photo_path = turf.photo.path
                if os.path.isfile(photo_path):
                    logger.info(f"Turf photo saved successfully to: {photo_path}")
                else:
                    logger.warning(f"Turf photo file not found at expected path: {photo_path}")
            except Exception as e:
                logger.warning(f"Could not verify turf photo path: {str(e)}")
        
        # Return updated turf data
        photo_url = None
        if hasattr(turf, 'photo') and turf.photo:
            photo_url = turf.photo.url
        
        return JsonResponse({
            'success': True,
            'message': 'Turf updated successfully!',
            'turf': {
                'id': turf.id,
                'name': turf.name,
                'description': turf.description,
                'address': turf.address,
                'city': turf.city,
                'state': turf.state,
                'zip_code': turf.zip_code,
                'country': turf.country,
                'google_map_link': turf.google_map_link if hasattr(turf, 'google_map_link') else None,
                'photo': photo_url,
                'is_default': turf.is_default if hasattr(turf, 'is_default') else False,
                'created_at': turf.created_at.strftime('%Y-%m-%d %H:%M'),
            }
        })
        
    except Exception as e:
        logger.error(f"Error updating turf: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
def owner_units_api(request):
    """
    API endpoint to get list of units for the owner
    Can filter by turf_id if provided
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to view units.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Ensure owner has default turf and unit
        ensure_owner_has_default_turf_and_unit(owner)
        
        # Import models
        from core.models import Turf, Unit
        
        # Get turf_id from query params if provided
        turf_id = request.GET.get('turf_id')
        
        if turf_id:
            # Get units for a specific turf
            try:
                turf = Turf.objects.get(id=turf_id, owner=owner, is_active=True)
                units = Unit.objects.filter(turf=turf, is_active=True).order_by('name')
            except Turf.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': 'Turf not found or you do not have access to it.'
                }, status=404)
        else:
            # Get all units for all turfs owned by this owner
            owner_turfs = Turf.objects.filter(owner=owner, is_active=True)
            units = Unit.objects.filter(turf__in=owner_turfs, is_active=True).order_by('turf__name', 'name')
        
        # Serialize units
        units_data = [{
            'id': unit.id,
            'name': unit.name,
            'description': unit.description,
            'turf_id': unit.turf.id,
            'turf_name': unit.turf.name,
            'is_default': unit.is_default,
        } for unit in units]
        
        return JsonResponse({
            'success': True,
            'units': units_data
        })
        
    except Exception as e:
        logger.error(f"Error fetching units: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}',
            'units': []
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_add_unit(request):
    """
    API endpoint to add a new unit to a turf
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to add units.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Get turf_id and unit name from request
        turf_id = request.POST.get('turf_id')
        unit_name = request.POST.get('name', '').strip()
        
        if not turf_id:
            return JsonResponse({
                'success': False,
                'error': 'Turf ID is required.'
            }, status=400)
        
        if not unit_name:
            return JsonResponse({
                'success': False,
                'error': 'Unit name is required.'
            }, status=400)
        
        # Import models
        from core.models import Turf, Unit
        
        # Get the turf
        try:
            turf = Turf.objects.get(id=turf_id, owner=owner, is_active=True)
        except Turf.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Turf not found or you do not have permission to add units to it.'
            }, status=404)
        
        # Check if unit with same name already exists for this turf
        if Unit.objects.filter(turf=turf, name=unit_name, is_active=True).exists():
            return JsonResponse({
                'success': False,
                'error': f'A unit with the name "{unit_name}" already exists for this turf.'
            }, status=400)
        
        # Create the unit
        unit = Unit.objects.create(
            turf=turf,
            name=unit_name,
            description='',
            is_active=True,
            is_default=False
        )
        
        # Return created unit data
        return JsonResponse({
            'success': True,
            'message': 'Unit added successfully!',
            'unit': {
                'id': unit.id,
                'name': unit.name,
                'description': unit.description,
                'turf_id': unit.turf.id,
                'turf_name': unit.turf.name,
                'is_default': unit.is_default,
            }
        })
        
    except Exception as e:
        logger.error(f"Error adding unit: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@login_required
@never_cache
@require_http_methods(["POST"])
def owner_update_unit(request):
    """
    API endpoint to update a unit
    """
    try:
        # Verify user is an owner
        if not hasattr(request.user, 'owner_profile'):
            return JsonResponse({
                'success': False,
                'error': 'You must be an owner to update units.'
            }, status=403)
        
        owner = request.user.owner_profile
        
        # Get unit_id and new name from request
        unit_id = request.POST.get('unit_id')
        unit_name = request.POST.get('name', '').strip()
        
        if not unit_id:
            return JsonResponse({
                'success': False,
                'error': 'Unit ID is required.'
            }, status=400)
        
        if not unit_name:
            return JsonResponse({
                'success': False,
                'error': 'Unit name is required.'
            }, status=400)
        
        # Import models
        from core.models import Unit
        
        # Get the unit
        try:
            unit = Unit.objects.get(id=unit_id, turf__owner=owner, is_active=True)
        except Unit.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Unit not found or you do not have permission to edit it.'
            }, status=404)
        
        # Check if another unit with same name already exists for this turf
        if Unit.objects.filter(turf=unit.turf, name=unit_name, is_active=True).exclude(id=unit.id).exists():
            return JsonResponse({
                'success': False,
                'error': f'A unit with the name "{unit_name}" already exists for this turf.'
            }, status=400)
        
        # Update the unit
        unit.name = unit_name
        unit.save()
        
        # Return updated unit data
        return JsonResponse({
            'success': True,
            'message': 'Unit updated successfully!',
            'unit': {
                'id': unit.id,
                'name': unit.name,
                'description': unit.description,
                'turf_id': unit.turf.id,
                'turf_name': unit.turf.name,
                'is_default': unit.is_default,
            }
        })
        
    except Exception as e:
        logger.error(f"Error updating unit: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }, status=500)


@never_cache
@require_http_methods(["POST"])
def owner_logout(request):
    """Owner logout view - properly clears session and persistent cookies"""
    # Set logout notification flag BEFORE flushing session
    request.session['show_logout_notification'] = True
    request.session.modified = True
    # Flush the session to clear all session data and cookies
    request.session.flush()
    logout(request)
    # Create a new session for the logout notification flag
    request.session['show_logout_notification'] = True
    request.session.modified = True
    # Redirect to home page (clean URL, no query parameter)
    home_url = reverse('core:index')
    return redirect(home_url)
