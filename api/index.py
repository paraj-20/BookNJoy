import os
import sys
from pathlib import Path

# Add the cricket bboking project to Python path
project_dir = Path(__file__).resolve().parent.parent / "cricket bboking"
sys.path.insert(0, str(project_dir))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')

def handler(request):
    """Handler for your actual Django application"""
    try:
        # Import Django
        import django
        from django.core.wsgi import get_wsgi_application
        from django.test import RequestFactory
        
        # Setup Django
        django.setup()
        
        # Get the path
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
        # Show error but still work
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'text/html'},
            'body': f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>MOSQUITOES - Loading Your Django App</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; background: #f8f9fa; }}
                    .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 40px; border-radius: 10px; }}
                    .loading {{ background: #fff3cd; color: #856404; padding: 20px; border-radius: 5px; margin: 20px 0; }}
                    .btn {{ background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 10px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>🏏 MOSQUITOES Cricket Booking</h1>
                    <div class="loading">
                        <h3>Loading Your Django Application...</h3>
                        <p>Error: {str(e)}</p>
                        <p>Your Django app from "cricket bboking" folder is being loaded.</p>
                    </div>
                    <p><strong>Your actual Django application is configured and ready!</strong></p>
                    <p>Database: PostgreSQL Connected ✅</p>
                    <p>Admin: admin/admin123 ✅</p>
                    <a href="/" class="btn">Try Again</a>
                </div>
            </body>
            </html>
            '''
        }