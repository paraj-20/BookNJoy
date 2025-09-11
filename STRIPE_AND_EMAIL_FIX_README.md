# Stripe Payment and Email System Fix

## Issues Fixed

1. **Invalid Stripe API Key**: The system was using an invalid Stripe secret key causing payment failures
2. **Missing Email Functionality**: Added automatic email receipts for both real and demo payments
3. **Demo Payment Flow**: Improved demo payment handling with automatic email confirmations

## Configuration Steps

### 1. Fix Stripe Configuration

The system now checks if Stripe is properly configured. To use real Stripe payments:

1. Go to [Stripe Dashboard](https://dashboard.stripe.com/apikeys)
2. Get your API keys:
   - Publishable Key (starts with `pk_test_` or `pk_live_`)
   - Secret Key (starts with `sk_test_` or `sk_live_`)
   - Webhook Secret (starts with `whsec_`)

3. Create a `.env` file in the project root:
```bash
# Stripe Configuration
STRIPE_PUBLISHABLE_KEY=pk_test_your_actual_key_here
STRIPE_SECRET_KEY=sk_test_your_actual_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here

# Payment Settings
PAYMENT_TEST_MODE=true
PAYMENT_HOLD_MINUTES=7

# Django Settings
DEBUG=True
SECRET_KEY=your_django_secret_key_here
```

4. Or update the settings directly in `turfbooking/settings.py`:
```python
STRIPE_SECRET_KEY = 'sk_test_your_actual_key_here'
STRIPE_PUBLISHABLE_KEY = 'pk_test_your_actual_key_here'
STRIPE_WEBHOOK_SECRET = 'whsec_your_webhook_secret_here'
```

### 2. Email Configuration

Email settings are already configured in `settings.py`:
- Host: smtp.gmail.com
- Port: 587
- TLS: Enabled
- User: booknjoyconnect07@gmail.com

**Note**: If you get authentication errors, you may need to:
1. Enable 2-factor authentication on the Gmail account
2. Generate an App Password
3. Use the App Password instead of the regular password

## Testing the System

### Test Email Functionality

1. **Using Management Command**:
```bash
python manage.py test_email
```

2. **Using Python Shell**:
```bash
python manage.py shell
```
```python
exec(open('test_email.py').read())
```

### Test Demo Payments

1. **Single Slot Booking**: 
   - Book a single slot - it will automatically use demo mode if Stripe is not configured
   - Check your email for confirmation

2. **Multiple Slot Booking**:
   - Book multiple slots - it will automatically use demo mode if Stripe is not configured
   - Check your email for confirmation

3. **Manual Demo Payment**:
   - Go to payment page
   - Click "Complete Demo Payment" button
   - Check your email for confirmation

## How It Works Now

### Real Payment Flow
1. User books slot(s)
2. System checks if Stripe is configured
3. If yes, creates Stripe payment intent
4. User completes payment on Stripe
5. System receives webhook confirmation
6. **Automatic emails sent**: Payment receipt + Booking confirmation

### Demo Payment Flow
1. User books slot(s)
2. System checks if Stripe is configured
3. If no (or Stripe fails), automatically processes demo payment
4. **Automatic emails sent**: Payment receipt + Booking confirmation
5. User redirected to success page

### Email Types Sent

1. **Payment Receipt Email**:
   - Sent to: User's email
   - Contains: Payment details, amount, reference number
   - Template: `booking/emails/payment_receipt.html`

2. **Booking Confirmation Email**:
   - Sent to: User's email
   - Contains: Booking details, turf info, slot timing
   - Template: `booking/emails/booking_confirmation.html`

3. **Payment Failed Email**:
   - Sent to: User's email
   - Contains: Failure reason, payment reference
   - Template: `booking/emails/payment_failed.html`

## Troubleshooting

### Email Not Sending
1. Check Gmail app password is correct
2. Verify email settings in `settings.py`
3. Check console logs for error messages
4. Run `python manage.py test_email` to test basic email functionality

### Stripe Payment Failing
1. Verify API keys are correct
2. Check if keys are test/live mode appropriate
3. Ensure webhook endpoint is configured in Stripe dashboard
4. Check console logs for Stripe error messages

### Demo Mode Not Working
1. Check if `PAYMENT_TEST_MODE` is set to `True`
2. Verify email templates exist in `booking/templates/booking/emails/`
3. Check console logs for any errors

## Files Modified

1. **`turfbooking/settings.py`**: Added Stripe configuration and payment settings
2. **`booking/payment_service.py`**: Added demo payment method and Stripe configuration check
3. **`booking/views.py`**: Updated booking flows to handle demo payments and send emails
4. **`booking/email_service.py`**: Added debugging and improved error handling
5. **`test_email.py`**: Created test script for email functionality
6. **`booking/management/commands/test_email.py`**: Django management command for testing emails

## Next Steps

1. **Configure Stripe**: Add your actual Stripe API keys
2. **Test Emails**: Run `python manage.py test_email` to verify email functionality
3. **Test Bookings**: Try booking slots to test the complete flow
4. **Monitor Logs**: Check console output for any errors or debugging information

## Security Notes

- Never commit API keys to version control
- Use environment variables for sensitive configuration
- Test with Stripe test keys before going live
- Monitor webhook endpoints for security
