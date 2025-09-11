import os
import sys
from pathlib import Path

try:
    # Add the project root to Python path
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))
    
    # Set Django settings
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
    
    # Import Django and create application
    import django
    from django.conf import settings
    
    # Configure Django
    if not settings.configured:
        django.setup()
    
    # Run production setup if needed
    try:
        from django.core.management import call_command
        from django.db import connection
        
        # Test database connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        
        # Run migrations if needed
        call_command('migrate', verbosity=0)
        
        # Collect static files
        call_command('collectstatic', '--noinput', verbosity=0)
        
    except Exception as setup_error:
        print(f"Setup warning: {setup_error}")
    
    from django.core.wsgi import get_wsgi_application
    application = get_wsgi_application()
    
except Exception as e:
    # Error handling for debugging
    def application(environ, start_response):
        error_msg = f"Django setup error: {str(e)}"
        start_response('500 Internal Server Error', [('Content-Type', 'text/plain')])
        return [error_msg.encode()]
