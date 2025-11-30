from django.shortcuts import render, redirect
from django.views.decorators.cache import cache_page, never_cache
from django.views.decorators.vary import vary_on_headers
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.urls import reverse
from users.models import User, UserProfile
from owners.models import Owner, OwnerRequest
import logging

logger = logging.getLogger(__name__)


# Smart caching: No cache in DEBUG mode for instant updates, cache in production
if settings.DEBUG:
    # Development: No caching for instant template updates
    smart_cache = never_cache
else:
    # Production: Cache for 15 minutes
    smart_cache = cache_page(60 * 15)


@smart_cache
@vary_on_headers('HX-Request')
def index(request):
    # Check session flag for logout notification (one-time only)
    show_logout_success = request.session.pop('show_logout_notification', False)
    if show_logout_success:
        request.session.modified = True
    
    return render(request, 'core/index.html', {
        'current_page': 'home',
        'show_logout_success': show_logout_success,
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


@smart_cache
def about(request):
    """About page"""
    return render(request, 'core/index.html', {
        'current_page': 'about',
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


@smart_cache
def blog(request):
    """Blog page"""
    return render(request, 'core/index.html', {
        'current_page': 'blog',
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


@smart_cache
def service(request):
    """Service page"""
    return render(request, 'core/index.html', {
        'current_page': 'services',
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


@smart_cache
def contact(request):
    """Contact page"""
    return render(request, 'core/index.html', {
        'current_page': 'contact',
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


@smart_cache
def turfs(request):
    """Turfs page"""
    return render(request, 'core/index.html', {
        'current_page': 'turfs',
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


# ====================================================================
# ARENA-SPECIFIC VIEWS
# ====================================================================
# RULE: When creating a new arena view, follow this pattern:
#   1. Function name: Use snake_case matching the arena name
#      Examples: box_cricket, ground_360, cricket_coaching_classes
#   2. Template name: Use the same name as the function
#      Examples: 'core/box_cricket.html', 'core/ground_360.html'
#   3. Query owners: Filter by arena type if needed (currently shows all owners)
#   4. Context: Always include is_admin_page, is_owner_page, and user
#   5. URL pattern: Must match the URL pattern in core/urls.py
# ====================================================================

@smart_cache
def box_cricket(request):
    """
    Box Cricket page - Display all registered owners for Box Cricket arena
    
    ====================================================================
    OWNER CARD DISPLAY RULES:
    ====================================================================
    RULE: When an owner is approved by the admin, their card automatically
    appears on this page (http://127.0.0.1:8000/turfs/box-cricket/).
    
    Approval Process:
    1. Owner submits registration form at /owner-forms/
    2. Admin reviews the request at /admin/owner-request/
    3. Admin approves the request by providing username and password
    4. Owner account is created with is_active=True
    5. Owner card automatically appears on this page
    
    Display Logic:
    - Only owners with is_active=True are displayed
    - Cards show: business_name, area, city, google_map_link
    - Cards are ordered by newest first (created_at descending)
    
    IMPORTANT: This page displays ALL active owners. If arena-specific
    filtering is needed in the future, add filter logic below.
    ====================================================================
    
    RULE FOR FUTURE ARENAS:
    - Copy this function and rename it (e.g., ground_360, cricket_coaching_classes)
    - Update the template name to match the function name
    - If filtering by arena type is needed, add filter logic here
    - Keep the same context structure (owners, is_admin_page, is_owner_page, user)
    ====================================================================
"""
    from owners.models import Owner
    
    # Get all active owners
    # RULE: Only owners approved by admin (is_active=True) appear on this page
    # When admin approves an owner request, the owner's is_active is set to True
    # and their card will automatically appear here
    # TODO: If arena-specific filtering is needed in future, add filter here
    # Example: owners = Owner.objects.filter(is_active=True, arena_type='box_cricket')
    owners = Owner.objects.filter(is_active=True).select_related('user').prefetch_related('turfs').order_by('-created_at')
    
    # Get turf data for each owner (first active turf with photo if available)
    from core.models import Turf
    owners_with_turfs = []
    for owner in owners:
        # Get the first active turf for this owner (preferably one with a photo)
        turf = Turf.objects.filter(owner=owner, is_active=True).order_by('-photo', 'name').first()
        owners_with_turfs.append({
            'owner': owner,
            'turf': turf
        })
    
    return render(request, 'core/box_cricket.html', {
        'owners': owners,
        'owners_with_turfs': owners_with_turfs,
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


@smart_cache
def box_cricket_slots(request, owner_id):
    """
    Box Cricket Slots page - Display slots for a specific turf owner
    
    ====================================================================
    SLOTS PAGE RULES:
    ====================================================================
    RULE: This page is accessible to all users (users, owners, admins)
    but can only be modified by the turf owner and admins.
    
    Access Control:
    - All authenticated and unauthenticated users can VIEW this page
    - Only the turf owner (owner.user == request.user) can MODIFY
    - Admins can also MODIFY any turf's slots page
    
    URL Pattern:
    - Format: /turfs/box-cricket/slots/<owner_id>/
    - Example: /turfs/box-cricket/slots/1/
    
    Future Features:
    - Owners will be able to customize their slots page
    - Admins will have access to modify any turf's slots
    - Currently the page is blank (placeholder for future development)
    ====================================================================
    """
    from owners.models import Owner
    from django.shortcuts import get_object_or_404
    
    # Get the owner object
    owner = get_object_or_404(Owner, id=owner_id, is_active=True)
    
    # Check if current user can modify (owner of this turf or admin)
    can_modify = False
    if request.user.is_authenticated:
        if request.user.role == 'admin':
            can_modify = True
        elif request.user.role == 'owner' and hasattr(request.user, 'owner_profile'):
            # Check if the current user is the owner of this turf
            if request.user.owner_profile.id == owner.id:
                can_modify = True
    
    return render(request, 'core/box_cricket_slots.html', {
        'owner': owner,
        'can_modify': can_modify,
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


@smart_cache
def box_cricket_units(request, owner_id):
    """
    Box Cricket Units page - Display available units for a specific turf owner
    
    ====================================================================
    UNITS PAGE RULES:
    ====================================================================
    RULE: This page displays all available units of the respective turf.
    - All users (users, owners, admins) can view this page
    - Displays all active units from all active turfs of the owner
    - Units are dynamically displayed - new units automatically appear
    
    URL Pattern:
    - Format: /turfs/box-cricket/units/<owner_id>/
    - Example: /turfs/box-cricket/units/1/
    
    Features:
    - Displays all available units of the respective turf owner
    - Modern animated unit cards
    - Fully responsive design
    - Dynamic - automatically shows new units when added
    ====================================================================
    """
    from owners.models import Owner
    from core.models import Unit, Turf
    from django.shortcuts import get_object_or_404
    
    # Get the owner object
    owner = get_object_or_404(Owner, id=owner_id, is_active=True)
    
    # Get all active turfs for this owner
    active_turfs = Turf.objects.filter(owner=owner, is_active=True)
    
    # Get all active units from all active turfs, ordered by creation date
    units = Unit.objects.filter(
        turf__in=active_turfs,
        is_active=True
    ).select_related('turf').order_by('created_at')
    
    return render(request, 'core/box_cricket_units.html', {
        'owner': owner,
        'units': units,
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })



# TODO: Add future arena views here following the pattern above:
# @smart_cache
# def ground_360(request):
#     """360 degree Ground page - Display all registered owners for 360 Ground arena"""
#     from owners.models import Owner
#     owners = Owner.objects.filter(is_active=True).select_related('user').order_by('-created_at')
#     return render(request, 'core/ground_360.html', {
#         'owners': owners,
#         'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
#         'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
#         'user': request.user,
#     })
#
# @smart_cache
# def cricket_coaching_classes(request):
#     """Cricket Coaching Classes page - Display all registered owners for Coaching Classes"""
#     from owners.models import Owner
#     owners = Owner.objects.filter(is_active=True).select_related('user').order_by('-created_at')
#     return render(request, 'core/cricket_coaching_classes.html', {
#         'owners': owners,
#         'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
#         'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
#         'user': request.user,
#     })


@never_cache
@require_http_methods(["GET", "POST"])
def owner_forms(request):
    """Owner forms page - handles form submission"""
    if request.method == 'POST':
        # Get form data
        full_name = request.POST.get('full_name', '').strip()
        turf_name = request.POST.get('turf_name', '').strip()
        owner_contact_number = request.POST.get('owner_contact', '').strip()
        email_id = request.POST.get('email', '').strip()
        area = request.POST.get('area', '').strip()
        city = request.POST.get('city', '').strip()
        google_map_link = request.POST.get('google_map_link', '').strip()
        pincode = request.POST.get('pincode', '').strip()
        country = request.POST.get('country', '').strip()
        business_description = request.POST.get('business_description', '').strip()
        
        # Validation
        errors = []
        if not all([full_name, turf_name, owner_contact_number, email_id, area, city, pincode, country]):
            errors.append('Please fill in all required fields.')
        
        if errors:
            return render(request, 'core/owner_forms.html', {
                'errors': errors,
                'form_data': {
                    'full_name': full_name,
                    'turf_name': turf_name,
                    'owner_contact': owner_contact_number,
                    'email': email_id,
                    'area': area,
                    'city': city,
                    'google_map_link': google_map_link,
                    'pincode': pincode,
                    'country': country,
                    'business_description': business_description,
                },
                'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
                'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
                'user': request.user,
            })
        
        # Create owner request
        try:
            owner_request = OwnerRequest.objects.create(
                full_name=full_name,
                turf_name=turf_name,
                owner_contact_number=owner_contact_number,
                email_id=email_id,
                area=area,
                city=city,
                google_map_link=google_map_link if google_map_link else None,
                pincode=pincode,
                country=country,
                business_description=business_description,
                status='pending'
            )
            
            # Show success message
            return render(request, 'core/owner_forms.html', {
                'success_message': 'Your request has been submitted successfully! We will review it and notify you via email within 24 hours.',
                'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
                'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
                'user': request.user,
            })
            
        except Exception as e:
            logger.error(f"Error creating owner request: {str(e)}")
            return render(request, 'core/owner_forms.html', {
                'errors': ['An error occurred while submitting your request. Please try again.'],
                'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
                'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
                'user': request.user,
            })
    
    return render(request, 'core/owner_forms.html', {
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'is_owner_page': request.user.is_authenticated and request.user.role == 'owner',
        'user': request.user,
    })


@smart_cache
def home_partial(request):
    """HTMX endpoint for home section"""
    return render(request, 'core/partials/home.html')


@smart_cache
def about_partial(request):
    """HTMX endpoint for about section"""
    return render(request, 'core/partials/about.html')


@smart_cache
def services_partial(request):
    """HTMX endpoint for services section"""
    return render(request, 'core/partials/services.html')


@smart_cache
def contact_partial(request):
    """HTMX endpoint for contact section"""
    return render(request, 'core/partials/contact.html')


@smart_cache
def blog_partial(request):
    """HTMX endpoint for blog section"""
    return render(request, 'core/partials/blog.html')


@smart_cache
def turfs_partial(request):
    """HTMX endpoint for turfs section"""
    return render(request, 'core/partials/turfs.html')


@never_cache
@require_http_methods(["GET", "POST"])
def login_signup(request):
    """Login/Signup page"""
    # Debug: Log session info
    logger.debug(f"Login page access - Session key: {request.session.session_key}, Authenticated: {request.user.is_authenticated}, User: {request.user.username if request.user.is_authenticated else 'Anonymous'}")
    
    # If user is already logged in, redirect to user page
    # This ensures session is recognized across tabs
    if request.user.is_authenticated:
        logger.info(f"User already authenticated: {request.user.username}, redirecting to user page")
        return redirect(reverse('users:user_page'))
    
    if request.method == 'POST':
        username_email = request.POST.get('username_email', '').strip()
        password = request.POST.get('password', '')
        
        if not username_email or not password:
            return render(request, 'core/signin.html', {
                'show_notification': True,
                'notification_message': 'Please enter both username/email and password.'
            })
        
        # Check for admin login FIRST (username 'dvp' and password '123')
        # This allows admin login even if user doesn't exist yet
        if username_email.lower() == 'dvp' and password == '123':
            # Get or create the admin user
            user, created = User.objects.get_or_create(
                username='dvp',
                defaults={
                    'email': 'admin@booknjoy.com',
                    'full_name': 'Admin User',
                    'role': 'admin',
                    'is_active': True,
                }
            )
            
            # If user was just created, set the password
            if created:
                user.set_password('123')
                user.save()
                logger.info(f"Created admin user 'dvp' for first-time admin login")
            else:
                # If user exists, verify password is correct
                if not user.check_password('123'):
                    user.set_password('123')
                    user.save()
                    logger.info(f"Reset password for admin user 'dvp'")
            
            # Ensure user has admin role
            if user.role != 'admin':
                user.role = 'admin'
                user.save()
            
            # Handle Remember Me functionality
            remember_me_raw = request.POST.get('remember_me', '')
            remember_me = remember_me_raw.strip() if remember_me_raw else ''
            is_remember_me = remember_me and remember_me.lower() in ('on', 'true', '1', 'yes')
            
            # Debug: Log raw POST data for remember_me
            logger.info(f"Admin login attempt for user: {user.username}, Remember Me raw: '{remember_me_raw}', Remember Me processed: {is_remember_me}")
            
            # User authenticated successfully
            # Note: login() will create a session if one doesn't exist
            login(request, user)
            
            # Ensure session exists after login
            if not request.session.session_key:
                request.session.create()
                logger.warning(f"Session was missing after login, created new session: {request.session.session_key}")
            else:
                logger.debug(f"Using existing session: {request.session.session_key}")
            
            # Set session expiry AFTER login to ensure it's applied to the authenticated session
            # IMPORTANT: This must be set before modifying session data
            if is_remember_me:
                expiry_seconds = 31536000  # 1 year in seconds
                request.session.set_expiry(expiry_seconds)
                logger.info(f"✓ Remember Me ENABLED - Set session expiry to 1 year ({expiry_seconds} seconds) for admin: {user.username}")
            else:
                expiry_seconds = 86400  # 1 day in seconds
                request.session.set_expiry(expiry_seconds)
                logger.info(f"✗ Remember Me DISABLED - Set session expiry to 1 day ({expiry_seconds} seconds) for admin: {user.username}")
            
            # Store Remember Me preference in session for reference
            request.session['remember_me_enabled'] = is_remember_me
            request.session['_auth_user_id'] = str(user.id)  # Ensure user ID is in session
            
            # Set session flag to show welcome notification (only once per login)
            request.session['show_welcome_notification'] = True
            # Set admin-specific welcome notifications
            request.session['show_admin_welcome_notification'] = True
            request.session['show_admin_security_notification'] = True
            
            # Force session to be saved with the new expiry settings
            request.session.modified = True
            request.session.save()
            
            logger.info(f"Admin session saved - Key: {request.session.session_key}, Expiry: {request.session.get_expiry_age()} seconds, User: {user.username}")
            
            # Redirect to admin panel
            admin_url = reverse('admins:admin_page')
            response = redirect(admin_url)
            return response
        
        # Try to authenticate by username first
        user = authenticate(request, username=username_email, password=password)
        
        # If authentication by username failed, try by email
        if user is None:
            try:
                user_obj = User.objects.get(email=username_email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None
        
        if user is not None:
            # Handle Remember Me functionality
            # Check if Remember Me checkbox was checked
            # Checkboxes send 'on' value when checked, or are absent when unchecked
            remember_me_raw = request.POST.get('remember_me', '')
            remember_me = remember_me_raw.strip() if remember_me_raw else ''
            is_remember_me = remember_me and remember_me.lower() in ('on', 'true', '1', 'yes')
            
            # Debug: Log raw POST data for remember_me
            logger.info(f"Login attempt for user: {user.username}, Remember Me raw: '{remember_me_raw}', Remember Me processed: {is_remember_me}")
            logger.debug(f"All POST keys: {list(request.POST.keys())}")
            
            # User authenticated successfully
            # Note: login() will create a session if one doesn't exist
            login(request, user)
            
            # Ensure session exists after login
            if not request.session.session_key:
                request.session.create()
                logger.warning(f"Session was missing after login, created new session: {request.session.session_key}")
            else:
                logger.debug(f"Using existing session: {request.session.session_key}")
            
            # Set session expiry AFTER login to ensure it's applied to the authenticated session
            # IMPORTANT: This must be set before modifying session data
            if is_remember_me:
                # If Remember Me is checked: Set persistent session that survives browser close
                # Session will expire in 1 year (365 days)
                # This creates a persistent cookie that survives browser restarts
                # User stays logged in across browser/tab closures for 1 year
                # The cookie will be shared across all tabs/windows of the same browser
                expiry_seconds = 31536000  # 1 year in seconds (365 * 24 * 60 * 60)
                request.session.set_expiry(expiry_seconds)
                logger.info(f"✓ Remember Me ENABLED - Set session expiry to 1 year ({expiry_seconds} seconds) for user: {user.username}")
            else:
                # If Remember Me is NOT checked: Set session to expire when browser closes
                # Use a short expiry that effectively acts as session-only
                # Since SESSION_EXPIRE_AT_BROWSER_CLOSE = False, we use a very short time
                # This will make the session expire quickly if not refreshed
                # But for practical purposes, we'll use a reasonable short duration (1 day)
                # User will be logged out after closing browser if they don't return within 1 day
                expiry_seconds = 86400  # 1 day in seconds
                request.session.set_expiry(expiry_seconds)
                logger.info(f"✗ Remember Me DISABLED - Set session expiry to 1 day ({expiry_seconds} seconds) for user: {user.username}")
            
            # Store Remember Me preference in session for reference
            request.session['remember_me_enabled'] = is_remember_me
            request.session['_auth_user_id'] = str(user.id)  # Ensure user ID is in session
            
            # Set session flag to show welcome notification (only once per login)
            request.session['show_welcome_notification'] = True
            
            # Set role-specific welcome notifications
            if user.role == 'owner':
                request.session['show_owner_welcome_notification'] = True
                request.session['show_owner_security_notification'] = True
            
            # Force session to be saved with the new expiry settings
            # Marking as modified ensures Django's session middleware will save it
            request.session.modified = True
            
            # CRITICAL: Explicitly save the session to ensure cookie is set with correct expiry
            # This must happen before redirect to ensure the cookie is set immediately
            request.session.save()
            
            logger.info(f"Session saved - Key: {request.session.session_key}, Expiry: {request.session.get_expiry_age()} seconds, User: {user.username}")
            
            # Redirect based on role
            if user.role == 'admin':
                # Admin redirects to /admin/
                admin_page_url = reverse('admins:admin_page')
                response = redirect(admin_page_url)
            elif user.role == 'owner':
                # Owner redirects to /owner/
                owner_page_url = reverse('owners:owner_page')
                response = redirect(owner_page_url)
            else:
                # Regular users go to /user/
                user_page_url = reverse('users:user_page')
                response = redirect(user_page_url)
            
            # Ensure the session cookie is set in the response
            # This guarantees cross-tab synchronization
            return response
        else:
            # Authentication failed
            return render(request, 'core/signin.html', {
                'show_notification': True,
                'notification_message': 'Invalid username/email or password. Please try again.'
            })
    
    # Check if user was redirected after logout
    show_logout_success = request.GET.get('logout') == '1'
    
    return render(request, 'core/signin.html', {
        'show_logout_success': show_logout_success,
    })


@never_cache
@require_http_methods(["GET", "POST"])
def signup(request):
    """Sign up page"""
    if request.method == 'POST':
        # Get form data
        full_name = request.POST.get('full_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        
        # Validation
        errors = []
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            errors.append('Username already exists. Please choose a different username.')
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            errors.append('Email already registered. Please use a different email or sign in.')
        
        # Check password match
        if password != confirm_password:
            errors.append('Passwords do not match.')
        
        # Check password length
        if len(password) < 8:
            errors.append('Password must be at least 8 characters long.')
        
        # If there are errors, return them
        if errors:
            return render(request, 'core/signup.html', {
                'errors': errors,
                'form_data': {
                    'full_name': full_name,
                    'username': username,
                    'email': email,
                    'phone': phone,
                }
            })
        
        # Create user
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                full_name=full_name,
                phone=phone if phone else '',
                role='user'  # Default role
            )
            
            # Create user profile
            UserProfile.objects.create(user=user)
            
            # Log the user in
            login(request, user)
            
            # Set session flag to show signup success notification (only once)
            request.session['show_signup_success'] = True
            request.session.modified = True
            
            # Redirect to user page
            return redirect('users:user_page')
            
        except Exception as e:
            return render(request, 'core/signup.html', {
                'errors': [f'An error occurred: {str(e)}']
            })
    
    return render(request, 'core/signup.html')
