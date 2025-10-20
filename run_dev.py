#!/usr/bin/env python
"""
Windows Development Server Script
This script provides a development server for Windows with auto-reload and better error handling.
"""

import os
import sys
import django
from django.core.management import execute_from_command_line

if __name__ == "__main__":
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
    
    # Setup Django
    django.setup()
    
    # Run the development server
    execute_from_command_line(['manage.py', 'runserver', '0.0.0.0:8000'])
