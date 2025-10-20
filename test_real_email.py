# Test actual email sending with PDF
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from booking.models import Booking
from booking.new_email_service import NewEmailService
from django.core.mail import EmailMultiAlternatives
from django.conf import settings

# Temporarily change email backend to SMTP for testing
original_backend = settings.EMAIL_BACKEND
settings.EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'

try:
    booking = Booking.objects.last()
    if booking:
        print(f"Testing ACTUAL email sending with PDF for booking {booking.id}")
        
        # Generate PDF
        pdf_bytes = NewEmailService._generate_simple_pdf(booking)
        if pdf_bytes:
            print(f"PDF generated: {len(pdf_bytes)} bytes")
            
            # Create test email
            subject = "BookNJoy - Test Email with PDF Attachment"
            html_content = """
            <html>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center;">
                    <h1>BookNJoy</h1>
                    <p>Test Email with PDF Attachment</p>
                </div>
                <div style="padding: 20px;">
                    <h2>Test Email</h2>
                    <p>This is a test email to verify PDF attachment functionality.</p>
                    <p><strong>Your detailed receipt is attached as a PDF file for your records.</strong></p>
                    <p>If you can see the PDF attachment, the system is working correctly!</p>
                </div>
                <div style="background: #2c3e50; color: white; padding: 20px; text-align: center;">
                    <p>Thank you for choosing BookNJoy!</p>
                </div>
            </body>
            </html>
            """
            text_content = "BookNJoy Test Email - PDF attached for testing"
            
            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email='booknjoyconnect07@gmail.com',
                to=['darshansharma2003@gmail.com']  # Change this to your email
            )
            
            # Attach HTML
            email.attach_alternative(html_content, "text/html")
            
            # Attach PDF
            pdf_filename = f"BookNJoy_Test_Receipt_{booking.id}.pdf"
            email.attach(pdf_filename, pdf_bytes, 'application/pdf')
            
            print(f"Email created with PDF attachment: {pdf_filename}")
            print(f"PDF size: {len(pdf_bytes)} bytes")
            print(f"Email attachments: {len(email.attachments)}")
            
            # Send email
            print("Sending email...")
            result = email.send()
            print(f"Email send result: {result}")
            
            if result:
                print("SUCCESS: Email with PDF attachment sent successfully!")
                print("Check your email inbox for the PDF attachment.")
            else:
                print("ERROR: Email sending failed")
                
        else:
            print("ERROR: PDF generation failed")
    else:
        print("ERROR: No bookings found")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
finally:
    # Restore original backend
    settings.EMAIL_BACKEND = original_backend
