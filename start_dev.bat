@echo off
echo Starting TurfBooking Development Server...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if Django is available
python -c "import django" >nul 2>&1
if errorlevel 1 (
    echo Error: Django is not installed
    echo Please run: pip install -r requirements.txt
    pause
    exit /b 1
)

REM Run migrations
echo Running database migrations...
python manage.py migrate

REM Collect static files
echo Collecting static files...
python manage.py collectstatic --noinput

REM Start development server
echo Starting development server...
echo Server will be available at: http://127.0.0.1:8000
echo Press Ctrl+C to stop the server
echo.
python manage.py runserver 0.0.0.0:8000

pause
