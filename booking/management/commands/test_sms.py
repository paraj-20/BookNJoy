# booking/management/commands/test_sms.py
from django.core.management.base import BaseCommand
from booking.sms_service import sms_service
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Test Twilio SMS service configuration'

    def add_arguments(self, parser):
        parser.add_argument(
            '--phone',
            type=str,
            help='Phone number to send test SMS to (e.g., +919876543210)',
            required=True
        )
        parser.add_argument(
            '--message',
            type=str,
            help='Custom test message',
            default='Test SMS from BookNJoy - SMS service is working!'
        )

    def handle(self, *args, **options):
        phone_number = options['phone']
        test_message = options['message']
        
        self.stdout.write(f"Testing SMS service...")
        self.stdout.write(f"Phone: {phone_number}")
        self.stdout.write(f"Message: {test_message}")
        
        # Test SMS service
        success, result_message = sms_service.test_sms(phone_number, test_message)
        
        if success:
            self.stdout.write(
                self.style.SUCCESS(f"✅ SMS sent successfully!")
            )
            self.stdout.write(f"Result: {result_message}")
        else:
            self.stdout.write(
                self.style.ERROR(f"❌ SMS failed to send!")
            )
            self.stdout.write(f"Error: {result_message}")
            
        # Display configuration status
        self.stdout.write("\n" + "="*50)
        self.stdout.write("SMS Service Configuration Status:")
        self.stdout.write("="*50)
        
        self.stdout.write(f"Service Enabled: {sms_service.enabled}")
        self.stdout.write(f"Account SID: {'✅ Set' if sms_service.account_sid else '❌ Not set'}")
        self.stdout.write(f"Auth Token: {'✅ Set' if sms_service.auth_token else '❌ Not set'}")
        self.stdout.write(f"From Number: {'✅ Set' if sms_service.from_number else '❌ Not set'}")
        self.stdout.write(f"Client Initialized: {'✅ Yes' if sms_service.client else '❌ No'}")
        
        if not sms_service.enabled:
            self.stdout.write("\n" + self.style.WARNING(
                "⚠️  SMS service is disabled. Set TWILIO_SMS_ENABLED=True in environment variables."
            ))
        
        if not all([sms_service.account_sid, sms_service.auth_token, sms_service.from_number]):
            self.stdout.write("\n" + self.style.WARNING(
                "⚠️  Missing Twilio configuration. Please set the following environment variables:"
            ))
            self.stdout.write("   - TWILIO_ACCOUNT_SID")
            self.stdout.write("   - TWILIO_AUTH_TOKEN") 
            self.stdout.write("   - TWILIO_PHONE_NUMBER")
            self.stdout.write("   - TWILIO_SMS_ENABLED=True")
