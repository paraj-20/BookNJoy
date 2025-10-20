# Test Gmail attachment handling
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

print("=== Testing Gmail PDF Attachment Handling ===")

try:
    booking = Booking.objects.last()
    if booking:
        print(f"Testing with booking {booking.id}")
        
        # Generate PDF
        pdf_bytes = NewEmailService._generate_simple_pdf(booking)
        if pdf_bytes:
            print(f"PDF generated: {len(pdf_bytes)} bytes")
            
            # Test with different attachment methods
            test_methods = [
                ("application/pdf", "receipt.pdf"),
                ("application/octet-stream", "receipt.bin"),
                ("text/plain", "receipt.txt"),
            ]
            
            for content_type, filename in test_methods:
                print(f"\n--- Testing {content_type} as {filename} ---")
                
                # Create test email
                subject = f"BookNJoy - Test {filename}"
                html_content = f"""
                <html>
                <body style="font-family: Arial, sans-serif;">
                    <h2>Test Email - {filename}</h2>
                    <p>This is a test email to verify attachment delivery.</p>
                    <p><strong>Your detailed receipt is attached as {filename} for your records.</strong></p>
                    <p>Content type: {content_type}</p>
                </body>
                </html>
                """
                text_content = f"Test Email - {filename} attached"
                
                # Create email
                email = EmailMultiAlternatives(
                    subject=subject,
                    body=text_content,
                    from_email='booknjoyconnect07@gmail.com',
                    to=['darshansharma2003@gmail.com']
                )
                
                # Attach HTML
                email.attach_alternative(html_content, "text/html")
                
                # Attach file with different content type
                email.attach(filename, pdf_bytes, content_type)
                
                print(f"Email created with {filename}")
                print(f"File size: {len(pdf_bytes)} bytes")
                print(f"Content type: {content_type}")
                
                # Send email
                try:
                    result = email.send()
                    print(f"Email send result: {result}")
                    if result:
                        print(f"SUCCESS: Email sent with {filename}")
                        print("Check your inbox for the attachment!")
                    else:
                        print(f"FAILED: Email sending failed with {filename}")
                except Exception as send_error:
                    print(f"ERROR: Email sending error with {filename}: {send_error}")
                    
        else:
            print("ERROR: PDF generation failed")
    else:
        print("ERROR: No bookings found")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
