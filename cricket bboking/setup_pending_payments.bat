@echo off
echo ========================================
echo    TurfBook Pending Payment System
echo ========================================
echo.
echo Setting up the pending payment system...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if we're in the right directory
if not exist "manage.py" (
    echo ERROR: Please run this script from the project root directory
    echo (where manage.py is located)
    pause
    exit /b 1
)

echo 1. Creating demo data...
python create_demo_data.py

if errorlevel 1 (
    echo ERROR: Failed to create demo data
    pause
    exit /b 1
)

echo.
echo 2. Running database migrations...
python manage.py makemigrations
python manage.py migrate

if errorlevel 1 (
    echo ERROR: Failed to run migrations
    pause
    exit /b 1
)

echo.
echo 3. Testing the pending payment system...
python test_pending_payment_fix.py
python test_payment_system.py
python test_payment_fixes.py
python test_bulk_slots.py
python test_multiple_slots.py

if errorlevel 1 (
    echo ERROR: Failed to test the system
    pause
    exit /b 1
)

echo.
echo 4. Starting the development server...
echo.
echo ========================================
echo    System is ready!
echo ========================================
echo.
echo Access the system at:
echo - Home Page: http://localhost:8000/browse/
echo - Admin Login: admin/admin123
echo - Test User: testuser/testpass123
echo.
echo Test the pending payment system:
echo 1. Go to http://localhost:8000/browse/
echo 2. Login with testuser/testpass123
echo 3. Select a turf and unit
echo 4. Choose multiple slots
echo 5. Proceed to payment (creates pending payment)
echo 6. Go to My Bookings to see pending payment
echo 7. Complete payment from pending section
echo 8. Check email notifications
echo.
echo Clean up expired payments:
echo python manage.py cleanup_expired_payments
echo.
echo Press Ctrl+C to stop the server
echo.
echo ========================================

python manage.py runserver

pause
