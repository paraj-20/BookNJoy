import os
import sys
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).resolve().parent.parent / "cricket bboking"
sys.path.insert(0, str(project_dir))

# Set Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')

# Import Django
import django
django.setup()

from django.core.wsgi import get_wsgi_application
from django.http import HttpResponse
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

# Create Django application
application = get_wsgi_application()

# URL patterns
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('booking.urls')),
    path('tournaments/', include('tournaments.urls')),
    path('promotions/', include('promotions.urls')),
    path('location/', include('location_services.urls')),
]

# Add static and media files serving
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

def handler(request):
    """Main handler for Vercel"""
    return application(request)