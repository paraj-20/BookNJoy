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
from django.core.wsgi import get_wsgi_application

# Configure Django
django.setup()

# Get WSGI application
application = get_wsgi_application()

def handler(request):
    """Main handler for Vercel"""
    try:
        # Simple response for testing
        from django.http import HttpResponse
        return HttpResponse('<h1>MOSQUITOES Cricket Booking</h1><p>Application is working!</p><p><a href="/admin/">Admin Panel</a></p>')
    except Exception as e:
        from django.http import HttpResponse
        return HttpResponse(f'<h1>Error</h1><p>{str(e)}</p>', status=500)