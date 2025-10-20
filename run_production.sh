#!/bin/bash
# Production deployment script for Linux servers
# This script should be used when deploying to production servers

echo "Starting TurfBooking Production Server..."

# Set environment variables
export DJANGO_SETTINGS_MODULE=turfbooking.settings
export PYTHONPATH=/path/to/your/project:$PYTHONPATH

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

# Run database migrations
echo "Running database migrations..."
python manage.py migrate

# Start Gunicorn server
echo "Starting Gunicorn server..."
gunicorn --config gunicorn.conf.py turfbooking.wsgi:application

echo "Production server started successfully!"
