import os
import sys
from pathlib import Path

# Add the project root to Python path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')

try:
    from django.core.wsgi import get_wsgi_application
    from django.core.management import call_command
    
    # Initialize Django
    django_app = get_wsgi_application()
    
    # Run migrations and collect static files
    try:
        call_command('migrate', verbosity=0)
        call_command('collectstatic', '--noinput', verbosity=0)
    except Exception as setup_error:
        print(f"Setup warning: {setup_error}")
    
    # Vercel expects 'app' variable
    app = django_app
    
except Exception as e:
    # If Django fails to load, return a simple error response
    def app(environ, start_response):
        error_msg = f"Django Error: {str(e)}"
        start_response('500 Internal Server Error', [('Content-Type', 'text/plain')])
        return [error_msg.encode()]
