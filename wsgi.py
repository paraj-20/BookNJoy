import os
import sys
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).resolve().parent / "cricket bboking"
sys.path.insert(0, str(project_dir))

# Set Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')

# Import Django WSGI application
from django.core.wsgi import get_wsgi_application

# Ensure Django is properly configured
try:
    import django
    django.setup()
except Exception:
    pass

application = get_wsgi_application()