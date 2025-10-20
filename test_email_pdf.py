# Test email sending with PDF attachment
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from booking.models import Booking
from booking.new_email_service import NewEmailService
from django.core.mail import EmailMultiAlternatives

# Test email sending with PDF
try:
    booking = Booking.objects.last()
    if booking:
        print(f"Testing email sending with PDF for booking {booking.id}")
        
        # Generate PDF
        pdf_bytes = NewEmailService._generate_simple_pdf(booking)
        if pdf_bytes:
            print(f"PDF generated: {len(pdf_bytes)} bytes")
            
            # Create test email
            subject = "Test Email with PDF Attachment"
            html_content = """
            <html>
            <body>
                <h2>Test Email</h2>
                <p>This is a test email to verify PDF attachment.</p>
                <p>Your detailed receipt is attached as a PDF file for your records.</p>
            </body>
            </html>
            """
            text_content = "Test Email - PDF attached"
            
            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email='noreply@booknjoy.co.in',
                to=['test@example.com']  # Change this to your email
            )
            
            # Attach HTML
            email.attach_alternative(html_content, "text/html")
            
            # Attach PDF
            pdf_filename = f"Test_Receipt_{booking.id}.pdf"
            email.attach(pdf_filename, pdf_bytes, 'application/pdf')
            
            print(f"Email created with PDF attachment: {pdf_filename}")
            print(f"PDF size: {len(pdf_bytes)} bytes")
            
            # Try to send (commented out to avoid actual sending)
            # result = email.send()
            # print(f"Email send result: {result}")
            
            print("SUCCESS: Email with PDF attachment created successfully")
            print("Note: Email not actually sent to avoid spam")
            
        else:
            print("ERROR: PDF generation failed")
    else:
        print("ERROR: No bookings found")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
