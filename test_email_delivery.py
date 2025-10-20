# Test with different email providers and check delivery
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

print("=== Testing Email Delivery with PDF Attachment ===")

try:
    booking = Booking.objects.last()
    if booking:
        print(f"Testing with booking {booking.id}")
        
        # Generate PDF
        pdf_bytes = NewEmailService._generate_simple_pdf(booking)
        if pdf_bytes:
            print(f"PDF generated: {len(pdf_bytes)} bytes")
            
            # Test with different email addresses
            test_emails = [
                'darshansharma2003@gmail.com',  # Gmail
                'jignalmehta2511@gmail.com',   # Gmail (from booking)
            ]
            
            for email_addr in test_emails:
                print(f"\n--- Testing email to {email_addr} ---")
                
                # Create simple test email
                subject = "BookNJoy - PDF Attachment Test"
                html_content = """
                <html>
                <body style="font-family: Arial, sans-serif;">
                    <h2>PDF Attachment Test</h2>
                    <p>This is a test email to verify PDF attachment delivery.</p>
                    <p><strong>Your detailed receipt is attached as a PDF file for your records.</strong></p>
                    <p>If you can see the PDF attachment below, the system is working correctly!</p>
                </body>
                </html>
                """
                text_content = "PDF Attachment Test - Check for PDF file"
                
                # Create email
                email = EmailMultiAlternatives(
                    subject=subject,
                    body=text_content,
                    from_email='booknjoyconnect07@gmail.com',
                    to=[email_addr]
                )
                
                # Attach HTML
                email.attach_alternative(html_content, "text/html")
                
                # Attach PDF
                pdf_filename = f"BookNJoy_Test_Receipt_{booking.id}.pdf"
                email.attach(pdf_filename, pdf_bytes, 'application/pdf')
                
                print(f"Email created with PDF: {pdf_filename}")
                print(f"PDF size: {len(pdf_bytes)} bytes")
                print(f"Total attachments: {len(email.attachments)}")
                
                # Send email
                try:
                    result = email.send()
                    print(f"Email send result: {result}")
                    if result:
                        print(f"✅ Email sent successfully to {email_addr}")
                        print("Check your inbox for the PDF attachment!")
                    else:
                        print(f"❌ Email sending failed to {email_addr}")
                except Exception as send_error:
                    print(f"❌ Email sending error to {email_addr}: {send_error}")
                    
        else:
            print("ERROR: PDF generation failed")
    else:
        print("ERROR: No bookings found")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
