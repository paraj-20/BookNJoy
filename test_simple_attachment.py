# Simple attachment test
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.core.mail import EmailMultiAlternatives

print("=== Simple Attachment Test ===")

try:
    # Create a simple text file attachment
    test_content = "This is a test file attachment.\nBooking ID: 1\nAmount: ₹500\nDate: 2025-01-05"
    
    # Create email
    subject = "BookNJoy - Simple Attachment Test"
    html_content = """
    <html>
    <body style="font-family: Arial, sans-serif;">
        <h2>Simple Attachment Test</h2>
        <p>This email contains a simple text file attachment.</p>
        <p><strong>Please check if you can see the attached file.</strong></p>
        <p>If you can see this attachment, the email system is working correctly.</p>
    </body>
    </html>
    """
    text_content = "Simple Attachment Test - Check for text file"
    
    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email='booknjoyconnect07@gmail.com',
        to=['darshansharma2003@gmail.com']
    )
    
    # Attach HTML
    email.attach_alternative(html_content, "text/html")
    
    # Attach simple text file
    email.attach("test_receipt.txt", test_content, "text/plain")
    
    print("Email created with text file attachment")
    print(f"Attachment size: {len(test_content)} bytes")
    
    # Send email
    result = email.send()
    print(f"Email send result: {result}")
    
    if result:
        print("SUCCESS: Simple attachment email sent!")
        print("Check your inbox for the text file attachment.")
        print("If you can see the text file, the attachment system works.")
        print("If you can't see it, there might be a Gmail security issue.")
    else:
        print("FAILED: Email sending failed")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
