# TWILIO_WHATSAPP_SETUP_GUIDE.md

## Overview
This guide will help you set up Twilio WhatsApp API for BookNJoy booking confirmations and notifications.

## Prerequisites
1. Twilio Account (sign up at https://www.twilio.com)
2. WhatsApp Business Account (for production)
3. Python environment with Django
4. Valid phone number for WhatsApp Business

## Step 1: Create Twilio Account
1. Go to https://www.twilio.com
2. Sign up for a free Twilio account
3. Verify your phone number
4. Get your Account SID and Auth Token from the Console Dashboard

## Step 2: Set up WhatsApp Sandbox (Free Testing)
1. In your Twilio Console, go to "Messaging" → "Try it out" → "Send a WhatsApp message"
2. Follow the instructions to set up WhatsApp Sandbox
3. You'll get a sandbox number like `whatsapp:+14155238886`
4. Users need to send a specific message to join your sandbox

### Sandbox Setup Instructions:
1. Send "join <your-sandbox-code>" to `+1 415 523 8886`
2. Example: Send "join your-sandbox-code" to `+1 415 523 8886`
3. You'll receive a confirmation message

## Step 3: Configure Environment Variables
Add these to your `.env` file:

```bash
# Twilio WhatsApp Configuration
TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886

# Twilio SMS Configuration (separate from WhatsApp)
TWILIO_SMS_ACCOUNT_SID=your_account_sid_here
TWILIO_SMS_AUTH_TOKEN=your_auth_token_here
TWILIO_SMS_PHONE_NUMBER=+12184844917
TWILIO_SMS_ENABLED=True
```

## Step 4: Install Twilio SDK
```bash
pip install twilio>=8.0.0
```

## Step 5: Test WhatsApp Service
```bash
# Test WhatsApp service
python manage.py shell
```

In Django shell:
```python
from booking.twilio_whatsapp_service import TwilioWhatsAppService

# Test message
service = TwilioWhatsAppService()
success = service.send_test_message("+919876543210", "Test message from BookNJoy")
print(f"Message sent: {success}")
```

## Step 6: Production Setup (WhatsApp Business API)
For production, you need:
1. **WhatsApp Business Account** - Apply through Twilio
2. **Business Verification** - Verify your business
3. **Phone Number Verification** - Verify your business phone number
4. **Message Templates** - Pre-approved message templates

### Production Requirements:
- Business verification documents
- Phone number verification
- Message template approval
- Compliance with WhatsApp policies

## Step 7: Verify Integration
1. Make a test booking
2. Check that WhatsApp message is sent to the user's phone number
3. Verify WhatsApp message content includes booking details

## WhatsApp Features Included

### 1. Booking Confirmation WhatsApp
- ✅ Single booking confirmation
- ✅ Multiple bookings confirmation
- ✅ Payment success notification
- ✅ Booking reminder
- ✅ Booking cancellation
- ✅ Owner notification

### 2. Message Types Supported
- ✅ Text messages
- ✅ Rich formatting (bold, emojis)
- ✅ Booking details
- ✅ Payment information
- ✅ Contact information

## Troubleshooting

### Common Issues:
1. **Sandbox Not Working**: Make sure users send the join message to the sandbox number
2. **Invalid Phone Number**: Ensure phone numbers include country code
3. **Message Not Delivered**: Check Twilio logs in Console
4. **Authentication Error**: Verify Account SID and Auth Token

### Phone Number Formats:
- ✅ `+919876543210` (with country code)
- ✅ `9876543210` (will be converted to +91)
- ❌ `09876543210` (leading zero not supported)

### Testing Phone Numbers:
- Use your own phone number for testing
- Add test numbers to Twilio Sandbox
- Verify numbers through Twilio Console

## Pricing
- **Sandbox**: Free for testing (limited to approved numbers)
- **Production**: Pay per message sent
- **SMS**: Separate pricing from WhatsApp

## Security Notes
- Keep your Auth Token secure
- Use environment variables for credentials
- Don't commit credentials to version control
- Use different credentials for development/production

## Support
If you encounter issues:
1. Check Twilio Console for error logs
2. Verify phone number formats
3. Ensure sandbox setup is correct
4. Check Twilio documentation: https://www.twilio.com/docs/whatsapp

## Next Steps
1. Set up Twilio account and sandbox
2. Configure environment variables
3. Test with your phone number
4. Apply for production WhatsApp Business API when ready
5. Deploy with production credentials
