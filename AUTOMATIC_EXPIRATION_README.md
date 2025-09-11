# Automatic Booking Expiration System

## Overview
This system automatically handles the expiration of pending bookings and payments, ensuring that "Pay Now" buttons disappear after the payment time expires.

## Features

### 1. Real-time UI Updates
- **Countdown Timers**: Shows remaining time for pending payments
- **Automatic Button Hiding**: "Pay Now" buttons disappear when payment expires
- **Status Updates**: Shows "Expired" status for expired payments
- **Page Refresh**: Automatically refreshes the page after expiration

### 2. Backend Management
- **Management Commands**: Automated cleanup of expired bookings
- **Signal Handlers**: Real-time expiration checks
- **Cron Jobs**: Scheduled cleanup tasks

## How It Works

### Frontend (JavaScript)
```javascript
// Automatically starts countdown timers for pending payments
function initializePaymentTimers() {
  const payNowButtons = document.querySelectorAll('.pay-now-btn');
  payNowButtons.forEach(button => {
    const expiresAt = button.getAttribute('data-expires-at');
    startPaymentTimer(bookingId, expiresAt, button);
  });
}

// Hides "Pay Now" button when payment expires
function startPaymentTimer(bookingId, expiresAt, button) {
  const timer = setInterval(() => {
    if (timeLeft <= 0) {
      button.style.display = 'none';
      // Show expired message
      // Refresh page after 3 seconds
    }
  }, 1000);
}
```

### Backend (Django)
```python
# Management command to expire bookings
python manage.py auto_expire_bookings

# Signal handlers for real-time expiration
@receiver(post_save, sender=Booking)
def check_booking_expiry(sender, instance, created, **kwargs):
    if instance.hold_expires_at <= timezone.now():
        instance.expire_if_needed()
```

## Setup Instructions

### 1. Manual Setup
```bash
# Test the expiration system (dry run)
python manage.py auto_expire_bookings --dry-run

# Run actual expiration
python manage.py auto_expire_bookings
```

### 2. Automated Setup (Windows)
```bash
# Run the setup script
setup_auto_expire_cron.bat

# This creates:
# - auto_expire_script.py (Python script to run command)
# - run_auto_expire.bat (Batch file for Task Scheduler)
```

### 3. Task Scheduler Setup (Windows)
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger: Every 5 minutes
4. Action: Start a program
5. Program: `run_auto_expire.bat`
6. Start in: Your project directory

### 4. Cron Setup (Linux/Mac)
```bash
# Add to crontab (runs every 5 minutes)
*/5 * * * * cd /path/to/project && python manage.py auto_expire_bookings
```

## Configuration

### Payment Expiry Times
- **Pending Payments**: 7 minutes (configurable in `create_pending_payment` view)
- **Booking Holds**: 7 minutes (configurable in `activate_hold` method)

### UI Elements
- **Pay Now Button**: Green button with credit card icon
- **Countdown Timer**: Orange text showing MM:SS format
- **Expired Status**: Red badge with clock icon

## Files Modified

### Templates
- `booking/templates/booking/owner/booking_management.html`
  - Added countdown timers
  - Added automatic button hiding
  - Added expired status display

### Views
- `booking/owner_views_enhanced.py`
  - Added `now` variable to context for expiry comparison

### Management Commands
- `booking/management/commands/auto_expire_bookings.py`
  - New command for automatic expiration

### Signals
- `booking/signals.py`
  - Real-time expiration checks
- `booking/apps.py`
  - Signal registration

### Setup Scripts
- `setup_auto_expire_cron.bat`
  - Windows setup script

## Testing

### Test Expired Payments
1. Create a pending payment
2. Wait for expiry time (or manually set `expires_at` to past time)
3. Run: `python manage.py auto_expire_bookings`
4. Check that payment is marked as expired

### Test UI Updates
1. Open booking management page
2. Look for pending payments with countdown timers
3. Wait for expiration or manually expire
4. Verify "Pay Now" button disappears
5. Verify "Expired" status appears

## Troubleshooting

### Common Issues
1. **Timers not updating**: Check browser console for JavaScript errors
2. **Expired payments not updating**: Run management command manually
3. **Signals not working**: Ensure `booking.apps.BookingConfig` is in `INSTALLED_APPS`

### Debug Commands
```bash
# Check for expired payments
python manage.py auto_expire_bookings --dry-run

# Force expire all pending payments
python manage.py auto_expire_bookings

# Check booking status
python manage.py shell
>>> from booking.models import Booking
>>> Booking.objects.filter(status='pending').count()
```

## Benefits

1. **Automatic Cleanup**: No manual intervention needed
2. **Real-time Updates**: Users see immediate feedback
3. **Slot Availability**: Expired bookings free up slots automatically
4. **User Experience**: Clear indication of payment status
5. **System Reliability**: Prevents stuck pending payments

## Future Enhancements

1. **Email Notifications**: Alert users before payment expires
2. **Extend Payment Time**: Allow users to extend payment window
3. **Payment Reminders**: Send reminders at 5-minute intervals
4. **Analytics**: Track expiration rates and user behavior
