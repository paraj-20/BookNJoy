from tournaments.auth import is_admin

def auth_roles(request):
    return {
        'is_admin': is_admin(request.user) if hasattr(request, 'user') and request.user.is_authenticated else False
    }


def branding(request):
    """Global branding variables for templates."""
    return {
        'BRAND_NAME': 'BookNJoy',
        'BRAND_TAGLINE': 'Book, Play, Enjoy & Repeat',
        'BRAND_FULL': 'BookNJoy',
    }
