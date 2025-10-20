# Test SMS with your credentials
import os
os.environ['TWILIO_ACCOUNT_SID'] = 'ACbf57691439ff4178b8d09a7a08fe9d4e'
os.environ['TWILIO_AUTH_TOKEN'] = 'a45098aff0bbfb7f8b6efdc4d70e3492'
os.environ['TWILIO_PHONE_NUMBER'] = '+12184844917'
os.environ['TWILIO_SMS_ENABLED'] = 'True'

# Test the SMS service
from booking.sms_service import sms_service

print("Testing SMS Service Configuration...")
print(f"Service Enabled: {sms_service.enabled}")
print(f"Account SID: {'✅ Set' if sms_service.account_sid else '❌ Not set'}")
print(f"Auth Token: {'✅ Set' if sms_service.auth_token else '❌ Not set'}")
print(f"From Number: {'✅ Set' if sms_service.from_number else '❌ Not set'}")
print(f"Client Initialized: {'✅ Yes' if sms_service.client else '❌ No'}")

# Test SMS (replace with your phone number)
test_phone = "+919876543210"  # Replace with your actual phone number
test_message = "Test SMS from BookNJoy - SMS service is working!"

print(f"\nSending test SMS to {test_phone}...")
success, result = sms_service.test_sms(test_phone, test_message)

if success:
    print("✅ SMS sent successfully!")
    print(f"Result: {result}")
else:
    print("❌ SMS failed to send!")
    print(f"Error: {result}")
