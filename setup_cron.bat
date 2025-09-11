@echo off
echo Setting up automatic cleanup of expired bookings...
echo.

REM Create a scheduled task that runs every 5 minutes
schtasks /create /tn "TurfBook Cleanup Expired Bookings" /tr "cd /d \"%~dp0hfkh ikhfh\cricket bboking\" && python manage.py cleanup_expired_bookings" /sc minute /mo 5 /ru "SYSTEM" /f

echo.
echo Scheduled task created successfully!
echo The system will now automatically clean up expired bookings every 5 minutes.
echo.
echo To test the cleanup manually, run:
echo   python manage.py cleanup_expired_bookings --dry-run
echo.
echo To run the actual cleanup:
echo   python manage.py cleanup_expired_bookings
echo.
pause
