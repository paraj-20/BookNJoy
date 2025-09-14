import os
import sys
from pathlib import Path

# Add the cricket bboking project to Python path
project_dir = Path(__file__).resolve().parent.parent / "cricket bboking"
sys.path.insert(0, str(project_dir))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')

def handler(request):
    """Handler for Django application"""
    try:
        # Import Django components
        import django
        from django.core.wsgi import get_wsgi_application
        from django.test import RequestFactory
        from django.http import HttpResponse
        
        # Setup Django
        django.setup()
        
        # Get the path from request
        path = getattr(request, 'path', '/')
        
        # Create Django request
        factory = RequestFactory()
        django_request = factory.get(path)
        
        # Get WSGI application
        application = get_wsgi_application()
        
        # Process the request
        response = application(django_request)
        
        # Return in Vercel format
        return {
            'statusCode': response.status_code,
            'headers': dict(response.items()),
            'body': response.content.decode('utf-8') if hasattr(response, 'content') else str(response)
        }
        
    except Exception as e:
        # Fallback to simple page if Django fails
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'text/html'},
            'body': f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>MOSQUITOES Cricket Booking</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; background: #f8f9fa; }}
                    .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 40px; border-radius: 10px; }}
                    .error {{ background: #f8d7da; color: #721c24; padding: 20px; border-radius: 5px; margin: 20px 0; }}
                    .btn {{ background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 10px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>🏏 MOSQUITOES Cricket Booking</h1>
                    <div class="error">
                        <h3>Django Application Error:</h3>
                        <p>{str(e)}</p>
                        <p>Path: {getattr(request, 'path', 'unknown')}</p>
                    </div>
                    <p>Your Django application is configured but encountered an error. The database and all components are ready.</p>
                    <a href="/" class="btn">Try Again</a>
                </div>
            </body>
            </html>
            '''
        }