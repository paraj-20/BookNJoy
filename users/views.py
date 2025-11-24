from django.shortcuts import render, redirect
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

@login_required
@never_cache
def user_page(request):
    """User page after successful signup/login"""
    # Debug: Log session info for cross-tab debugging
    logger.debug(f"User page access - Session key: {request.session.session_key}, User: {request.user.username}, Authenticated: {request.user.is_authenticated}, Expiry: {request.session.get_expiry_age()} seconds")
    
    # Ensure session is active and synchronized across tabs
    # Touch the session to ensure it's loaded and saved
    if not request.session.session_key:
        request.session.create()
        logger.warning(f"Session was missing, created new session: {request.session.session_key}")
    
    # Check session flag for welcome notification (set during login)
    show_welcome = request.session.pop('show_welcome_notification', False)
    
    # If welcome was shown, mark session as modified
    if show_welcome:
        request.session.modified = True
    
    # Check if this is a new signup (no welcome flag means it could be a signup)
    # Signup redirects directly without setting the welcome flag
    show_signup_success = not show_welcome and request.session.get('show_signup_success', False)
    
    # Clear signup flag after showing
    if show_signup_success:
        request.session.pop('show_signup_success', None)
        request.session.modified = True
    
    # Ensure session is saved to maintain synchronization across tabs
    # This is critical for cross-tab sync
    request.session.modified = True
    
    # Render the same template as the home page for identical design and functionality
    return render(request, 'core/index.html', {
        'current_page': 'home',
        'show_welcome': show_welcome,
        'show_signup_success': show_signup_success,
        'is_user_page': True,  # Flag to identify this is the /user/ page
        'user': request.user,  # Pass user object for display
    })

@never_cache
@require_http_methods(["POST"])
def user_logout(request):
    """Logout view - properly clears session and persistent cookies"""
    # Set logout notification flag BEFORE flushing session
    request.session['show_logout_notification'] = True
    request.session.modified = True
    # Flush the session to clear all session data and cookies
    # This ensures users with Remember Me are properly logged out
    request.session.flush()
    logout(request)
    # Create a new session for the logout notification flag
    request.session['show_logout_notification'] = True
    request.session.modified = True
    # Redirect to home page (clean URL, no query parameter)
    from django.urls import reverse
    home_url = reverse('core:index')
    return redirect(home_url)


@login_required
@never_cache
def session_debug(request):
    """Debug endpoint to check session synchronization across tabs"""
    # Get detailed session information
    session_info = {
        'session_key': request.session.session_key,
        'user_id': request.user.id if request.user.is_authenticated else None,
        'username': request.user.username if request.user.is_authenticated else None,
        'is_authenticated': request.user.is_authenticated,
        'session_expiry_age': request.session.get_expiry_age(),
        'session_expiry_date': request.session.get_expiry_date().isoformat() if request.session.get_expiry_date() else None,
        'remember_me': request.session.get('remember_me_enabled', False),
        'session_modified': request.session.modified,
        'session_cookie_age': settings.SESSION_COOKIE_AGE,
        'session_expire_at_browser_close': settings.SESSION_EXPIRE_AT_BROWSER_CLOSE,
        'session_save_every_request': settings.SESSION_SAVE_EVERY_REQUEST,
        'session_cookie_samesite': settings.SESSION_COOKIE_SAMESITE,
        'session_cookie_domain': settings.SESSION_COOKIE_DOMAIN,
        'session_cookie_path': settings.SESSION_COOKIE_PATH,
        'all_session_keys': list(request.session.keys()),
    }
    
    # Log session info for debugging
    logger.info(f"Session debug - Key: {session_info['session_key']}, User: {session_info['username']}, Expiry: {session_info['session_expiry_age']} seconds, Remember Me: {session_info['remember_me']}")
    
    return JsonResponse(session_info)
