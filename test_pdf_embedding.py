# Alternative: Embed PDF as base64 or provide download link
import os
import sys
import django
import base64

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from booking.models import Booking
from booking.new_email_service import NewEmailService
from django.core.mail import EmailMultiAlternatives

print("=== Testing PDF Embedding Alternative ===")

try:
    booking = Booking.objects.last()
    if booking:
        print(f"Testing with booking {booking.id}")
        
        # Generate PDF
        pdf_bytes = NewEmailService._generate_simple_pdf(booking)
        if pdf_bytes:
            print(f"PDF generated: {len(pdf_bytes)} bytes")
            
            # Convert PDF to base64
            pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
            
            # Create email with embedded PDF
            subject = "BookNJoy - Receipt (Embedded PDF)"
            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif;">
                <h2>BookNJoy Receipt</h2>
                <p>Your booking receipt is embedded below as a PDF.</p>
                <p><strong>If you can't see the PDF below, please check your email client settings.</strong></p>
                
                <div style="border: 1px solid #ccc; padding: 10px; margin: 20px 0;">
                    <h3>Receipt PDF</h3>
                    <p>PDF Size: {len(pdf_bytes)} bytes</p>
                    <p>Booking ID: {booking.id}</p>
                    <p>If the PDF doesn't display below, try downloading it:</p>
                    <a href="data:application/pdf;base64,{pdf_base64}" download="receipt_{booking.id}.pdf" 
                       style="background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                        Download PDF Receipt
                    </a>
                </div>
                
                <p>Alternative: The PDF is also attached to this email as a file.</p>
            </body>
            </html>
            """
            text_content = f"BookNJoy Receipt - Booking ID: {booking.id}\n\nYour receipt is attached as a PDF file."
            
            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email='booknjoyconnect07@gmail.com',
                to=['darshansharma2003@gmail.com']
            )
            
            # Attach HTML
            email.attach_alternative(html_content, "text/html")
            
            # Also attach PDF normally
            email.attach(f"receipt_{booking.id}.pdf", pdf_bytes, "application/pdf")
            
            print("Email created with embedded PDF and attachment")
            print(f"PDF size: {len(pdf_bytes)} bytes")
            print(f"Base64 size: {len(pdf_base64)} characters")
            
            # Send email
            result = email.send()
            print(f"Email send result: {result}")
            
            if result:
                print("SUCCESS: Email with embedded PDF sent!")
                print("Check your inbox - you should see:")
                print("1. A download link for the PDF")
                print("2. The PDF file attachment")
            else:
                print("FAILED: Email sending failed")
                
        else:
            print("ERROR: PDF generation failed")
    else:
        print("ERROR: No bookings found")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
