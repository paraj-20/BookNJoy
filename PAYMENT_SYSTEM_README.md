# Real-Time Payment System for TurfBook

## Overview

This enhanced payment system provides real-time payment processing with automatic slot management, ensuring that slots are only held temporarily during payment and automatically released if payment is not completed within 7 minutes.

## Features

### 🚀 Real-Time Payment Processing
- **Stripe Integration**: Secure payment processing with Stripe
- **Real-Time Updates**: Webhook-based payment status updates
- **Automatic Confirmation**: Slots automatically confirmed upon successful payment

### ⏰ Smart Slot Management
- **7-Minute Hold**: Slots held for exactly 7 minutes during payment
- **Automatic Release**: Expired payments automatically release slots
- **Real-Time Availability**: Live updates of slot availability

### 🔄 Automatic Cleanup
- **Expired Payment Cleanup**: Automatic cleanup of expired payments
- **Slot Release**: Automatic release of held slots
- **Booking Management**: Automatic expiration of pending bookings

### 🛡️ Robust Error Handling
- **Payment Retry**: Automatic retry mechanisms for failed payments
- **Webhook Verification**: Secure webhook processing
- **Status Synchronization**: Real-time sync between Stripe and local database

## Setup Instructions

### 1. Environment Variables

Create a `.env` file in your project root with the following variables:

```bash
# Stripe Configuration
STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key_here
STRIPE_SECRET_KEY=sk_test_your_secret_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here

# Payment Settings
PAYMENT_TEST_MODE=true
PAYMENT_HOLD_MINUTES=7
```

### 2. Stripe Account Setup

1. **Create Stripe Account**: Sign up at [stripe.com](https://stripe.com)
2. **Get API Keys**: Navigate to Developers > API keys
3. **Create Webhook**: Go to Developers > Webhooks and add endpoint:
   - URL: `https://yourdomain.com/payment/webhook/`
   - Events: `payment_intent.succeeded`, `payment_intent.payment_failed`, `payment_intent.canceled`

### 3. Database Migration

Run the following commands to update your database:

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Install Dependencies

Ensure you have the required packages:

```bash
pip install -r requirements.txt
```

## Usage

### For Users

#### 1. Booking a Slot
1. Navigate to a turf and select an available slot
2. Click "Book Slot" - slot is automatically held for 7 minutes
3. Complete payment within the time limit
4. Slot is confirmed upon successful payment

#### 2. Payment Process
1. **Countdown Timer**: 7-minute countdown displayed prominently
2. **Payment Form**: Secure Stripe payment form
3. **Real-Time Updates**: Payment status updates in real-time
4. **Automatic Redirect**: Redirected to bookings page upon success

#### 3. Cancellation
- Users can cancel payment anytime during the 7-minute window
- Cancelled payments automatically release slots
- Slots become available for other users

### For Administrators

#### 1. Admin Panel Features
- **Payment Management**: View and manage all payments
- **Booking Overview**: Monitor booking statuses
- **Slot Management**: Track slot availability and holds
- **Cleanup Actions**: Manual cleanup of expired items

#### 2. Management Commands

```bash
# Clean up expired payments and slots
python manage.py cleanup_expired_payments

# Dry run to see what would be cleaned
python manage.py cleanup_expired_payments --dry-run

# Force cleanup even if some operations fail
python manage.py cleanup_expired_payments --force
```

#### 3. Admin Actions
- **Mark Payments**: Manually mark payments as success/failed/cancelled
- **Release Slots**: Manually release held slots
- **Expire Bookings**: Manually expire pending bookings
- **Bulk Operations**: Perform actions on multiple items

## Technical Architecture

### Models

#### Payment Model
```python
class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]
    
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    external_payment_id = models.CharField(max_length=255)
    expires_at = models.DateTimeField()
    # ... other fields
```

#### Enhanced Slot Model
```python
class Slot(models.Model):
    is_held = models.BooleanField(default=False)
    held_until = models.DateTimeField(null=True, blank=True)
    
    def hold_slot(self, minutes=7):
        """Temporarily hold slot for payment"""
        
    def release_slot(self):
        """Release slot from hold"""
        
    def confirm_booking(self):
        """Confirm slot as permanently booked"""
```

#### Enhanced Booking Model
```python
class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]
    
    hold_expires_at = models.DateTimeField()
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL)
    
    def activate_hold(self, minutes=7):
        """Activate hold for payment"""
        
    def mark_paid(self, payment):
        """Mark booking as paid"""
        
    def expire_if_needed(self):
        """Check and expire if hold has expired"""
```

### Services

#### PaymentService
- **create_payment_intent()**: Create Stripe payment intent
- **confirm_payment()**: Confirm successful payment
- **cancel_payment()**: Cancel pending payment
- **process_webhook()**: Handle Stripe webhooks
- **cleanup_expired_payments()**: Clean up expired payments

### Views

#### Enhanced Booking Views
- **book_slot()**: Create booking with automatic hold
- **payment_page()**: Display payment form with countdown
- **payment_webhook()**: Handle Stripe webhooks
- **payment_status_check()**: Real-time status checking
- **cancel_payment()**: Cancel payment and release slot

## Configuration

### Payment Settings

```python
# booking/payment_config.py
PAYMENT_CONFIG = {
    'PAYMENT_HOLD_MINUTES': 7,
    'CURRENCY': 'INR',
    'AUTO_CLEANUP_ENABLED': True,
    'CLEANUP_INTERVAL_MINUTES': 5,
    'TEST_MODE': True,
}
```

### Environment-Specific Settings

- **Development**: Longer hold times, test mode enabled
- **Production**: Standard hold times, real payments, frequent cleanup

## Security Features

### Webhook Security
- **Signature Verification**: All webhooks verified with Stripe signature
- **Event Validation**: Only valid Stripe events processed
- **Error Handling**: Comprehensive error handling and logging

### Payment Security
- **Stripe Elements**: Secure payment form integration
- **PCI Compliance**: Stripe handles all sensitive payment data
- **Fraud Protection**: Stripe's built-in fraud detection

## Monitoring and Maintenance

### Automatic Cleanup
- **Scheduled Cleanup**: Automatic cleanup every 5 minutes
- **Expired Payments**: Automatic expiration of old payments
- **Slot Release**: Automatic release of held slots
- **Booking Cleanup**: Automatic expiration of pending bookings

### Manual Cleanup
- **Admin Actions**: Bulk operations through admin panel
- **Management Commands**: Command-line cleanup tools
- **Real-Time Monitoring**: Live status updates

## Testing

### Test Cards
Use these Stripe test card numbers:
- **Visa**: 4242 4242 4242 4242
- **Mastercard**: 5555 5555 5555 4444
- **American Express**: 3782 822463 10005

### Test Scenarios
1. **Successful Payment**: Complete payment within time limit
2. **Expired Payment**: Let payment expire after 7 minutes
3. **Cancelled Payment**: Cancel payment manually
4. **Failed Payment**: Use declined test cards

## Troubleshooting

### Common Issues

#### 1. Payment Not Processing
- Check Stripe API keys in environment variables
- Verify webhook endpoint is accessible
- Check Stripe dashboard for errors

#### 2. Slots Not Releasing
- Run cleanup command: `python manage.py cleanup_expired_payments`
- Check database for expired payments
- Verify cleanup cron job is running

#### 3. Webhook Errors
- Verify webhook secret in environment
- Check webhook endpoint accessibility
- Review Stripe webhook logs

### Debug Mode
Enable debug mode for detailed logging:
```python
# settings.py
DEBUG = True
PAYMENT_DEBUG = True
```

## Performance Optimization

### Database Indexes
- **Payment Status**: Indexed for quick status queries
- **Expiry Times**: Indexed for efficient cleanup
- **User Bookings**: Indexed for user-specific queries

### Caching Strategy
- **Payment Status**: Cache payment status for 30 seconds
- **Slot Availability**: Cache slot status for 1 minute
- **User Sessions**: Cache user booking data

## Future Enhancements

### Planned Features
- **Multiple Payment Methods**: Support for Razorpay, PayPal
- **Subscription Bookings**: Recurring slot bookings
- **Advanced Analytics**: Payment and booking analytics
- **Mobile App**: Native mobile payment integration

### Scalability Improvements
- **Async Processing**: Background payment processing
- **Queue Management**: Redis-based job queues
- **Microservices**: Separate payment service
- **Load Balancing**: Multiple webhook endpoints

## Support

### Documentation
- **API Reference**: Complete API documentation
- **Integration Guide**: Step-by-step integration
- **Troubleshooting**: Common issues and solutions

### Contact
- **Technical Support**: support@turfbook.com
- **Developer Resources**: docs.turfbook.com
- **Community Forum**: community.turfbook.com

---

**Note**: This payment system is designed for production use with proper security measures. Always test thoroughly in development before deploying to production.
