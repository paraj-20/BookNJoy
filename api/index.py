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
        return application(request)
    except Exception as e:
        from django.http import HttpResponse
        return HttpResponse(f"Error: {str(e)}", status=500)