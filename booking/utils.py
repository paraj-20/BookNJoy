# booking/utils.py
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied

def is_owner(user):
    """Check if user is an owner"""
    if not user.is_authenticated:
        return False
    try:
        return user.profile.role == 'owner'
    except:
        return False

def is_admin(user):
    """Check if user is an admin"""
    if not user.is_authenticated:
        return False
    try:
        return user.profile.role == 'admin'
    except:
        return False

def is_user(user):
    """Check if user is a regular user"""
    if not user.is_authenticated:
        return False
    try:
        return user.profile.role == 'user'
    except:
        return False

def require_owner(view_func):
    """Decorator to require owner role"""
    from functools import wraps
    from django.contrib.auth.decorators import user_passes_test
    
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_owner(request.user):
            raise PermissionDenied("You must be an owner to access this page.")
        return view_func(request, *args, **kwargs)
    
    return wrapper

def require_admin(view_func):
    """Decorator to require admin role"""
    from functools import wraps
    from django.contrib.auth.decorators import user_passes_test
    
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_admin(request.user):
            raise PermissionDenied("You must be an admin to access this page.")
        return view_func(request, *args, **kwargs)
    
    return wrapper
