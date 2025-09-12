@echo off
echo Setting up automatic booking expiration...

REM Create a Python script to run the management command
echo import os > auto_expire_script.py
echo import django >> auto_expire_script.py
echo os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings') >> auto_expire_script.py
echo django.setup() >> auto_expire_script.py
echo from django.core.management import call_command >> auto_expire_script.py
echo call_command('auto_expire_bookings') >> auto_expire_script.py

REM Create a batch file to run the script
echo @echo off > run_auto_expire.bat
echo cd /d "%~dp0" >> run_auto_expire.bat
echo python auto_expire_script.py >> run_auto_expire.bat

echo.
echo Automatic expiration setup complete!
echo.
echo To set up automatic expiration, you can:
echo 1. Use Windows Task Scheduler to run run_auto_expire.bat every 5 minutes
echo 2. Or run manually: python manage.py auto_expire_bookings
echo.
echo To test without making changes: python manage.py auto_expire_bookings --dry-run
echo.
pause
