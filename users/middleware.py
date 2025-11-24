"""
Role-Based Access Control Middleware

This middleware enforces role-based access control for role-specific URLs.
It ensures users can only access URLs that match their role:
- /user/* - Only accessible by users with role='user'
- /owner/* - Only accessible by users with role='owner' or 'admin'
- /admin-panel/* - Only accessible by users with role='admin'

Public URLs (/, /sign-in/, /sign-up/, etc.) are accessible to all users.
"""
from django.shortcuts import redirect
from django.urls import reverse
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class RoleBasedAccessMiddleware:
    """
    Middleware to enforce role-based access control.
    
    This middleware runs after AuthenticationMiddleware, so request.user
    is guaranteed to be available.
    """
    
    # Public URLs that don't require role checking
    PUBLIC_URLS = [
        '/',
        '/sign-in/',
        '/sign-up/',
        '/about/',
        '/blog/',
        '/service/',
        '/contact/',
        '/partial/',  # HTMX partial endpoints
        '/admin/',  # Django admin (handled separately)
        '/static/',  # Static files
        '/media/',  # Media files
    ]
    
    # Role-specific URL prefixes and their allowed roles
    ROLE_URL_MAPPING = {
        '/user/': ['user'],  # Only 'user' role
        '/owner/': ['owner', 'admin'],  # 'owner' and 'admin' roles
        '/admin-panel/': ['admin'],  # Only 'admin' role
    }
    
    def __init__(self, get_response):
        """
        Initialize the middleware.
        
        Args:
            get_response: The next middleware or view in the chain
        """
        self.get_response = get_response
    
    def __call__(self, request):
        """
        Process the request and enforce role-based access.
        
        Args:
            request: The HTTP request object
            
        Returns:
            HTTP response (either the original response or a redirect)
        """
        # Get the request path
        path = request.path
        
        # Skip role checking for public URLs
        if self._is_public_url(path):
            return self.get_response(request)
        
        # Check if this is a role-specific URL
        required_role = self._get_required_role(path)
        
        if required_role:
            # This is a role-specific URL, check access
            if not request.user.is_authenticated:
                # User is not authenticated, redirect to sign-in
                logger.warning(f"Unauthenticated user attempted to access {path}")
                signin_url = reverse('core:sign-in')
                return redirect(f"{signin_url}?next={path}")
            
            # User is authenticated, check role
            user_role = request.user.role
            
            # Check if user's role is allowed for this URL
            allowed_roles = self.ROLE_URL_MAPPING.get(required_role, [])
            
            if user_role not in allowed_roles:
                # User doesn't have the required role
                logger.warning(
                    f"User {request.user.username} (role: {user_role}) "
                    f"attempted to access {path} (requires: {allowed_roles})"
                )
                
                # Redirect based on user's actual role
                redirect_url = self._get_redirect_url_for_role(user_role)
                return redirect(redirect_url)
            
            # User has correct role, allow access
            logger.debug(
                f"User {request.user.username} (role: {user_role}) "
                f"accessing {path} (allowed)"
            )
        
        # Continue with the request
        response = self.get_response(request)
        return response
    
    def _is_public_url(self, path):
        """
        Check if the URL is a public URL that doesn't require role checking.
        
        Args:
            path: The request path
            
        Returns:
            bool: True if the URL is public, False otherwise
        """
        # Check exact matches
        if path in self.PUBLIC_URLS:
            return True
        
        # Check if path starts with any public URL prefix
        for public_url in self.PUBLIC_URLS:
            if path.startswith(public_url):
                return True
        
        return False
    
    def _get_required_role(self, path):
        """
        Get the URL prefix that requires role checking.
        
        Args:
            path: The request path
            
        Returns:
            str or None: The URL prefix if role checking is required, None otherwise
        """
        for url_prefix in self.ROLE_URL_MAPPING.keys():
            if path.startswith(url_prefix):
                return url_prefix
        return None
    
    def _get_redirect_url_for_role(self, user_role):
        """
        Get the appropriate redirect URL based on user's role.
        
        Args:
            user_role: The user's role ('user', 'owner', or 'admin')
            
        Returns:
            str: The redirect URL
        """
        # Try to get URLs using reverse, fallback to direct paths if URL names don't exist
        try:
            user_url = reverse('users:user_page')
        except Exception:
            user_url = '/user/'
        
        # Owner and admin URLs may not be implemented yet, use direct paths
        role_redirects = {
            'user': user_url,
            'owner': '/owner/',  # Will be updated when owners URLs are implemented
            'admin': '/admin-panel/',  # Will be updated when admins URLs are implemented
        }
        
        # Default to user page if role is unknown
        return role_redirects.get(user_role, user_url)

