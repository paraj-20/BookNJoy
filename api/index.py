import os
import sys
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).resolve().parent.parent / "cricket bboking"
sys.path.insert(0, str(project_dir))

def handler(request):
    """Simple handler for Vercel"""
    try:
        # Set Django settings
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
        
        # Import Django
        import django
        from django.core.wsgi import get_wsgi_application
        from django.http import HttpResponse
        
        # Configure Django
        django.setup()
        
        # Get the path
        path = getattr(request, 'path', '/')
        
        # Simple routing
        if path == '/' or path == '':
            html = '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>MOSQUITOES Cricket Booking</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 40px; }
                    .container { max-width: 800px; margin: 0 auto; }
                    .btn { background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 10px; }
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>🏏 MOSQUITOES Cricket Booking</h1>
                    <p>Welcome to the cricket booking platform!</p>
                    <a href="/admin/" class="btn">Admin Panel</a>
                    <a href="/accounts/login/" class="btn">User Login</a>
                    <h2>Features:</h2>
                    <ul>
                        <li>✅ Cricket Ground Booking</li>
                        <li>✅ Tournament Management</li>
                        <li>✅ Promo Codes</li>
                        <li>✅ Payment Integration</li>
                        <li>✅ PostgreSQL Database</li>
                    </ul>
                    <p><strong>Admin Login:</strong> admin / admin123</p>
                </div>
            </body>
            </html>
            '''
            return HttpResponse(html)
        
        elif path == '/admin/' or path.startswith('/admin'):
            html = '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Admin Panel - MOSQUITOES</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
                    .container { max-width: 600px; margin: 0 auto; background: white; padding: 40px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
                    .btn { background: #28a745; color: white; padding: 15px 30px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 10px; }
                    .info { background: #e9ecef; padding: 20px; border-radius: 5px; margin: 20px 0; }
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>🔐 Admin Panel</h1>
                    <div class="info">
                        <h3>Login Credentials:</h3>
                        <p><strong>Username:</strong> admin</p>
                        <p><strong>Password:</strong> admin123</p>
                    </div>
                    <p>This is a simplified admin interface. The full Django admin panel requires proper server configuration.</p>
                    <a href="/" class="btn">← Back to Home</a>
                </div>
            </body>
            </html>
            '''
            return HttpResponse(html)
        
        else:
            html = f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Page Not Found - MOSQUITOES</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; text-align: center; }}
                    .container {{ max-width: 600px; margin: 0 auto; }}
                    .btn {{ background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 10px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>🏏 MOSQUITOES Cricket Booking</h1>
                    <h2>Page: {path}</h2>
                    <p>This page is not available in the simplified version.</p>
                    <a href="/" class="btn">← Back to Home</a>
                    <a href="/admin/" class="btn">Admin Panel</a>
                </div>
            </body>
            </html>
            '''
            return HttpResponse(html)
            
    except Exception as e:
        html = f'''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Error - MOSQUITOES</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .error {{ background: #f8d7da; color: #721c24; padding: 20px; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <h1>🏏 MOSQUITOES Cricket Booking</h1>
            <div class="error">
                <h2>Error:</h2>
                <p>{str(e)}</p>
            </div>
            <a href="/">← Back to Home</a>
        </body>
        </html>
        '''
        return HttpResponse(html)