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
def admin_page(request):
    """Admin page after successful login"""
    # Check session flag for admin welcome notification (set during login)
    show_admin_welcome = request.session.pop('show_admin_welcome_notification', False)
    show_admin_security = request.session.pop('show_admin_security_notification', False)
    
    # Also check regular welcome notification (for compatibility)
    show_welcome = request.session.pop('show_welcome_notification', False)
    
    # If welcome was shown, mark session as modified
    if show_admin_welcome or show_admin_security or show_welcome:
        request.session.modified = True
    
    # Ensure session is saved to maintain synchronization across tabs
    request.session.modified = True
    
    # Render the same template as the home page for identical design and functionality
    return render(request, 'core/index.html', {
        'current_page': 'home',
        'show_welcome': show_welcome,
        'show_admin_welcome': show_admin_welcome,
        'show_admin_security': show_admin_security,
        'is_admin_page': True,  # Flag to identify this is the /admin/ page
        'user': request.user,  # Pass user object for display
    })


@smart_cache
@vary_on_headers('HX-Request')
def admin_index(request):
    """Admin homepage"""
    # Check session flag for logout notification (one-time only)
    show_logout_success = request.session.pop('show_logout_notification', False)
    if show_logout_success:
        request.session.modified = True
    
    return render(request, 'core/index.html', {
        'current_page': 'home',
        'show_logout_success': show_logout_success,
        'is_admin_page': True,
    })


@smart_cache
def admin_about(request):
    """Admin about page"""
    return render(request, 'core/index.html', {
        'current_page': 'about',
        'is_admin_page': True,
    })


@smart_cache
def admin_blog(request):
    """Admin blog page"""
    return render(request, 'core/index.html', {
        'current_page': 'blog',
        'is_admin_page': True,
    })


@smart_cache
def admin_service(request):
    """Admin service page"""
    return render(request, 'core/index.html', {
        'current_page': 'services',
        'is_admin_page': True,
    })


@smart_cache
def admin_contact(request):
    """Admin contact page"""
    return render(request, 'core/index.html', {
        'current_page': 'contact',
        'is_admin_page': True,
    })


@smart_cache
def admin_turfs(request):
    """Admin turfs page"""
    return render(request, 'core/index.html', {
        'current_page': 'turfs',
        'is_admin_page': True,
    })


@login_required
@never_cache
def admin_control_panel(request):
    """Admin control panel page"""
    return render(request, 'core/index.html', {
        'current_page': 'control-panel',
        'is_admin_page': True,
        'user': request.user,
    })


@login_required
@never_cache
def admin_users_owners(request):
    """Admin users and owners management page - Full page view"""
    return render(request, 'core/index.html', {
        'current_page': 'users-owners',
        'is_admin_page': True,
        'user': request.user,
    })


@login_required
@never_cache
def admin_owner_request(request):
    """Admin owner request page - Display all owner requests"""
    # Get all owner requests, ordered by newest first
    owner_requests = OwnerRequest.objects.all().order_by('-created_at')
    
    # Filter by status if provided
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        owner_requests = owner_requests.filter(status=status_filter)
    
    return render(request, 'core/index.html', {
        'current_page': 'owner-request',
        'is_admin_page': True,
        'user': request.user,
        'owner_requests': owner_requests,
        'status_filter': status_filter,
    })


@login_required
@never_cache
def admin_testing(request):
    """Admin testing page - Testing interface with 3x3 grid"""
    return render(request, 'core/index.html', {
        'current_page': 'testing',
        'is_admin_page': True,
        'user': request.user,
    })


@login_required
@never_cache
@require_http_methods(["POST"])
def admin_test_owner_email(request):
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
def admin_approve_owner_request(request, request_id):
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
            is_default=True,  # First turf from owner form is default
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
def admin_reject_owner_request(request, request_id):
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
def admin_users_owners_data(request):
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
def admin_delete_user(request, user_id):
    """Delete a user or owner"""
    user = get_object_or_404(User, id=user_id)
    
    # Prevent deleting the current admin user
    if user.id == request.user.id:
        return JsonResponse({'success': False, 'error': 'Cannot delete your own account'}, status=400)
    
    username = user.username
    user.delete()
    
    return JsonResponse({'success': True, 'message': f'User {username} deleted successfully'})


@smart_cache
def admin_home_partial(request):
    """HTMX endpoint for admin home section"""
    return render(request, 'core/partials/home.html')


@smart_cache
def admin_about_partial(request):
    """HTMX endpoint for admin about section"""
    return render(request, 'core/partials/about.html')


@smart_cache
def admin_services_partial(request):
    """HTMX endpoint for admin services section"""
    return render(request, 'core/partials/services.html')


@smart_cache
def admin_contact_partial(request):
    """HTMX endpoint for admin contact section"""
    return render(request, 'core/partials/contact.html')


@smart_cache
def admin_blog_partial(request):
    """HTMX endpoint for admin blog section"""
    return render(request, 'core/partials/blog.html')


@smart_cache
def admin_turfs_partial(request):
    """HTMX endpoint for admin turfs section"""
    return render(request, 'core/partials/turfs.html')


@never_cache
@require_http_methods(["POST"])
def admin_logout(request):
    """Admin logout view - properly clears session and persistent cookies"""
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
