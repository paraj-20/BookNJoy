from django.contrib.auth.decorators import user_passes_test

def is_admin(user):
    if not getattr(user, 'is_authenticated', False):
        return False
    try:
        role = getattr(getattr(user, 'profile', None), 'role', None)
    except Exception:
        role = None
    return bool(user.is_staff) or role in ('admin', 'owner')

def require_admin(view_func):
    '''Decorator for views that checks that the user is admin/staff/owner.
    Redirects to the login page if the user isn't authenticated.
    '''
    return user_passes_test(is_admin, login_url='/accounts/login/')(view_func)
