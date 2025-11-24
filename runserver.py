#!/usr/bin/env python
"""Run Django development server and open browser automatically."""
import os
import sys
import time
import threading
import webbrowser
from pathlib import Path

# Add the project directory to the path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Set Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

def open_browser():
    """Open browser after a short delay to ensure server is ready."""
    time.sleep(1.5)  # Wait for server to start
    url = 'http://127.0.0.1:8000/'
    webbrowser.open(url)
    print(f'\n✓ Browser opened at {url}\n')

if __name__ == '__main__':
    # Start browser in a separate thread
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # Run Django server
    try:
        from django.core.management import execute_from_command_line
        execute_from_command_line(['manage.py', 'runserver'])
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    except KeyboardInterrupt:
        print('\n\nServer stopped.')

