# booking/management/commands/test_email.py
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings

class Command(BaseCommand):
    help = 'Test email functionality'

    def handle(self, *args, **options):
        self.stdout.write("Testing email configuration...")
        
        # Display current email settings
        self.stdout.write(f"EMAIL_HOST: {settings.EMAIL_HOST}")
        self.stdout.write(f"EMAIL_PORT: {settings.EMAIL_PORT}")
        self.stdout.write(f"EMAIL_HOST_USER: {settings.EMAIL_HOST_USER}")
        self.stdout.write(f"EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
        self.stdout.write(f"DEFAULT_FROM_EMAIL: {settings.DEFAULT_FROM_EMAIL}")
        
        try:
            # Test sending a simple email
            subject = "Test Email - TurfBook System"
            message = "This is a test email to verify the email system is working correctly."
            
            self.stdout.write(f"\nSending test email to: {settings.EMAIL_HOST_USER}")
            
            result = send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.EMAIL_HOST_USER],
                fail_silently=False,
            )
            
            if result:
                self.stdout.write(
                    self.style.SUCCESS("✅ Test email sent successfully!")
                )
            else:
                self.stdout.write(
                    self.style.ERROR("❌ Test email failed to send")
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ Error testing email: {str(e)}")
            )
            import traceback
            traceback.print_exc()
