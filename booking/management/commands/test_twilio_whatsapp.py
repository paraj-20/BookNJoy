# booking/management/commands/test_twilio_whatsapp.py
from django.core.management.base import BaseCommand
from booking.twilio_whatsapp_service import TwilioWhatsAppService

class Command(BaseCommand):
    help = 'Test Twilio WhatsApp service'

    def add_arguments(self, parser):
        parser.add_argument(
            '--phone',
            type=str,
            help='Phone number to send test message to (with country code)',
            default='+919876543210'
        )
        parser.add_argument(
            '--message',
            type=str,
            help='Test message to send',
            default='Test message from BookNJoy'
        )

    def handle(self, *args, **options):
        phone = options['phone']
        message = options['message']
        
        self.stdout.write(f"Testing Twilio WhatsApp service...")
        self.stdout.write(f"Phone: {phone}")
        self.stdout.write(f"Message: {message}")
        
        try:
            service = TwilioWhatsAppService()
            
            if not service.enabled:
                self.stdout.write(
                    self.style.ERROR('Twilio WhatsApp service is not enabled. Check your configuration.')
                )
                return
            
            success = service.send_test_message(phone, message)
            
            if success:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ WhatsApp message sent successfully to {phone}')
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'❌ Failed to send WhatsApp message to {phone}')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error testing WhatsApp service: {str(e)}')
            )
