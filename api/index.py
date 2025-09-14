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
        # Import Django components
        from django.core.handlers.wsgi import WSGIRequest
        from django.test import RequestFactory
        
        # Create a proper Django request
        factory = RequestFactory()
        
        # Get the path from the Vercel request
        path = getattr(request, 'path', '/')
        method = getattr(request, 'method', 'GET')
        
        # Create Django request
        django_request = factory.request(
            REQUEST_METHOD=method,
            PATH_INFO=path,
            HTTP_HOST=getattr(request, 'headers', {}).get('host', 'localhost'),
        )
        
        # Add headers
        if hasattr(request, 'headers'):
            for key, value in request.headers.items():
                django_request.META[f'HTTP_{key.upper().replace("-", "_")}'] = value
        
        # Get response from Django application
        response = application(django_request)
        
        # Return response in Vercel format
        return {
            'statusCode': response.status_code,
            'headers': dict(response.items()),
            'body': response.content.decode('utf-8') if hasattr(response, 'content') else str(response)
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'text/html'},
            'body': f'<h1>Error</h1><p>{str(e)}</p><p>Path: {getattr(request, "path", "unknown")}</p>'
        }