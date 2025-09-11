# Automatic Receipt Email System

## Overview

This document describes the automatic receipt email functionality that has been added to the BookNJoy cricket booking system. When a payment is completed successfully, the system automatically sends a professional receipt email to the user's email address.

## Features

### 🎯 Automatic Email Triggers

1. **Payment Success**: When a payment is confirmed (via webhook or manual confirmation)
2. **Payment Failure**: When a payment fails or is cancelled
3. **Booking Confirmation**: When a booking is confirmed after successful payment

### 📧 Email Types

#### 1. Payment Receipt Email
- **Trigger**: Payment completed successfully
- **Content**: 
  - Receipt number and payment details
  - Total amount paid
  - All associated bookings
  - Payment confirmation status
  - Professional styling with BookNJoy branding

#### 2. Booking Confirmation Email
- **Trigger**: Booking confirmed after payment
- **Content**:
  - Booking details (turf, date, time, duration)
  - Important information and venue rules
  - QR code placeholder for venue entry
  - Contact information and support details

#### 3. Payment Failed Notification
- **Trigger**: Payment fails or is cancelled
- **Content**:
  - Payment failure details
  - Error message (if available)
  - Common causes and solutions
  - Retry payment instructions
  - Support contact information

## Technical Implementation

### Email Service (`booking/email_service.py`)

The `EmailService` class provides three main methods:

```python
class EmailService:
    @staticmethod
    def send_payment_receipt(payment):
        """Send payment receipt email to user"""
        
    @staticmethod
    def send_booking_confirmation(booking):
        """Send booking confirmation email to user"""
        
    @staticmethod
    def send_payment_failed_notification(payment):
        """Send payment failed notification email to user"""
```

### Integration Points

#### 1. Payment Confirmation (`payment_service.py`)
- **Method**: `confirm_payment()`
- **Trigger**: Payment intent succeeds
- **Actions**: 
  - Mark payment as successful
  - Update booking status
  - Send receipt and confirmation emails

#### 2. Webhook Processing
- **Method**: `_handle_payment_success()`
- **Trigger**: Stripe webhook for successful payment
- **Actions**: Call `confirm_payment()` which includes email sending

#### 3. Payment Status Check
- **Method**: `get_payment_status()`
- **Trigger**: Manual payment status verification
- **Actions**: Update status and send emails if payment succeeded

### Email Templates

#### HTML Templates
- **Location**: `booking/templates/booking/emails/`
- **Files**:
  - `payment_receipt.html` - Professional receipt with styling
  - `booking_confirmation.html` - Booking confirmation with details
  - `payment_failed.html` - Failure notification with help

#### Plain Text Templates
- **Files**:
  - `payment_receipt.txt` - Text-only receipt
  - `booking_confirmation.txt` - Text-only confirmation
  - `payment_failed.txt` - Text-only failure notification

### Template Features

- **Responsive Design**: Mobile-friendly email layouts
- **Professional Branding**: BookNJoy colors and styling
- **Clear Information**: Well-organized payment and booking details
- **Action Items**: Clear next steps and contact information
- **Error Handling**: Helpful information for failed payments

## Configuration

### Email Settings

The system uses the existing email configuration from `settings.py`:

```python
# Email Configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'booknjoyconnect07@gmail.com'
EMAIL_HOST_PASSWORD = 'yhct xuur yjdu dgbf'
DEFAULT_FROM_EMAIL = 'booknjoyconnect07@gmail.com'
```

### Environment Variables

Ensure these are set in your `.env` file:
```bash
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
DEFAULT_FROM_EMAIL=your_email@gmail.com
```

## Usage

### Automatic Operation

The email system works automatically once configured:

1. **User completes payment** → Stripe webhook received
2. **Payment confirmed** → Receipt email sent automatically
3. **Booking confirmed** → Confirmation email sent automatically
4. **Payment fails** → Failure notification sent automatically

### Manual Testing

Use the management command to test email functionality:

```bash
# Test all email types
python manage.py test_email --email user@example.com

# Test specific email type
python manage.py test_email --email user@example.com --type receipt
python manage.py test_email --email user@example.com --type confirmation
python manage.py test_email --email user@example.com --type failed
```

### Testing Scenarios

1. **Successful Payment Flow**:
   - Complete payment → Receive receipt + confirmation emails
   
2. **Failed Payment Flow**:
   - Payment fails → Receive failure notification email
   
3. **Cancelled Payment Flow**:
   - Cancel payment → Receive cancellation notification email

## Error Handling

### Email Failures

- **Non-blocking**: Email failures don't prevent payment processing
- **Logging**: All email errors are logged for debugging
- **Graceful Degradation**: System continues to work even if emails fail

### Common Issues

1. **Email not received**:
   - Check spam folder
   - Verify email configuration
   - Check email service logs

2. **Template errors**:
   - Verify template syntax
   - Check template file paths
   - Validate template variables

3. **SMTP errors**:
   - Verify email credentials
   - Check SMTP server settings
   - Ensure network connectivity

## Monitoring and Maintenance

### Logs

Email operations are logged with the following information:
- Success/failure status
- Recipient email address
- Payment/booking details
- Error messages (if any)

### Performance

- **Async Processing**: Emails are sent synchronously but don't block payment processing
- **Template Caching**: Django's template system handles caching automatically
- **Error Recovery**: Failed emails don't affect core functionality

### Maintenance Tasks

1. **Regular Testing**: Use management command to test email functionality
2. **Template Updates**: Update email templates as needed
3. **Email Service Monitoring**: Monitor email delivery rates
4. **Log Review**: Regularly review email logs for issues

## Future Enhancements

### Planned Features

1. **Email Queue System**: Implement background email processing
2. **Template Customization**: Allow admins to customize email templates
3. **Email Preferences**: Let users choose email frequency and types
4. **SMS Notifications**: Add SMS notifications as alternative
5. **Email Analytics**: Track email open rates and engagement

### Scalability Improvements

1. **Redis Queue**: Use Redis for email job queuing
2. **Multiple Email Providers**: Support for multiple email services
3. **Template Engine**: Advanced template customization options
4. **A/B Testing**: Test different email templates for effectiveness

## Security Considerations

### Data Protection

- **PII Handling**: Only necessary information included in emails
- **Secure Templates**: Templates don't expose sensitive data
- **Email Validation**: Recipient emails are validated before sending

### Access Control

- **Admin Only**: Email templates can only be modified by admins
- **Audit Logging**: All email operations are logged
- **Rate Limiting**: Email sending is rate-limited to prevent abuse

## Support and Troubleshooting

### Common Commands

```bash
# Test email functionality
python manage.py test_email --email test@example.com

# Check email logs
tail -f logs/django.log | grep "email"

# Verify email configuration
python manage.py shell
>>> from django.core.mail import send_mail
>>> send_mail('Test', 'Test message', 'from@example.com', ['to@example.com'])
```

### Debug Mode

Enable debug mode to see detailed email information:

```python
# settings.py
DEBUG = True
EMAIL_DEBUG = True
```

### Contact Information

For technical support:
- **Email**: support@booknjoy.com
- **Documentation**: Check this README and related docs
- **Logs**: Review application logs for detailed error information

---

**Implementation Date**: December 2024  
**Developer**: AI Assistant  
**Version**: 1.0  
**Status**: Production Ready

## Quick Start Checklist

- [ ] Email configuration verified in `settings.py`
- [ ] Email templates created in `templates/booking/emails/`
- [ ] Email service integrated with payment confirmation
- [ ] Management command tested with `python manage.py test_email`
- [ ] Webhook endpoints configured for Stripe
- [ ] Email delivery verified in test environment
- [ ] Production email credentials configured
- [ ] Monitoring and logging configured
