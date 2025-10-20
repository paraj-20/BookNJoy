# booking/whatsapp_webhook.py
import json
import hmac
import hashlib
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

@csrf_exempt
@require_http_methods(["GET", "POST"])
def whatsapp_webhook(request):
    """
    Handle WhatsApp webhook for message status updates
    """
    if request.method == "GET":
        # Verify webhook
        verify_token = request.GET.get('hub.verify_token')
        challenge = request.GET.get('hub.challenge')
        mode = request.GET.get('hub.mode')
        
        # Get verify token from settings or database
        expected_token = getattr(settings, 'WHATSAPP_VERIFY_TOKEN', 'your_verify_token_here')
        
        if mode == 'subscribe' and verify_token == expected_token:
            logger.info("WhatsApp webhook verified successfully")
            return JsonResponse({'hub.challenge': challenge})
        else:
            logger.error("WhatsApp webhook verification failed")
            return JsonResponse({'error': 'Verification failed'}, status=403)
    
    elif request.method == "POST":
        # Handle webhook events
        try:
            body = request.body.decode('utf-8')
            data = json.loads(body)
            
            # Verify webhook signature (optional but recommended)
            signature = request.META.get('HTTP_X_HUB_SIGNATURE_256', '')
            if signature and not verify_webhook_signature(body, signature):
                logger.error("Invalid webhook signature")
                return JsonResponse({'error': 'Invalid signature'}, status=403)
            
            # Process webhook events
            if 'entry' in data:
                for entry in data['entry']:
                    if 'changes' in entry:
                        for change in entry['changes']:
                            if change['field'] == 'messages':
                                process_message_events(change['value'])
            
            return JsonResponse({'status': 'success'})
            
        except Exception as e:
            logger.error(f"Error processing WhatsApp webhook: {str(e)}")
            return JsonResponse({'error': 'Processing failed'}, status=500)

def verify_webhook_signature(payload, signature):
    """
    Verify WhatsApp webhook signature
    """
    try:
        # Get webhook secret from settings
        webhook_secret = getattr(settings, 'WHATSAPP_WEBHOOK_SECRET', '')
        if not webhook_secret:
            return True  # Skip verification if no secret configured
        
        # Remove 'sha256=' prefix
        if signature.startswith('sha256='):
            signature = signature[7:]
        
        # Calculate expected signature
        expected_signature = hmac.new(
            webhook_secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected_signature)
        
    except Exception as e:
        logger.error(f"Error verifying webhook signature: {str(e)}")
        return False

def process_message_events(value):
    """
    Process WhatsApp message events
    """
    try:
        # Handle message status updates
        if 'statuses' in value:
            for status in value['statuses']:
                message_id = status.get('id')
                status_type = status.get('status')
                timestamp = status.get('timestamp')
                
                logger.info(f"Message {message_id} status: {status_type} at {timestamp}")
                
                # Update message status in database if needed
                update_message_status(message_id, status_type, timestamp)
        
        # Handle incoming messages (if needed)
        if 'messages' in value:
            for message in value['messages']:
                message_id = message.get('id')
                from_number = message.get('from')
                message_type = message.get('type')
                
                logger.info(f"Received message {message_id} from {from_number} type: {message_type}")
                
                # Process incoming message if needed
                process_incoming_message(message)
                
    except Exception as e:
        logger.error(f"Error processing message events: {str(e)}")

def update_message_status(message_id, status, timestamp):
    """
    Update message status in database
    """
    try:
        # You can create a MessageStatus model to track this
        # For now, just log it
        logger.info(f"Message {message_id} status updated to {status}")
        
        # Example: Update in database
        # MessageStatus.objects.update_or_create(
        #     message_id=message_id,
        #     defaults={
        #         'status': status,
        #         'timestamp': timestamp,
        #         'updated_at': timezone.now()
        #     }
        # )
        
    except Exception as e:
        logger.error(f"Error updating message status: {str(e)}")

def process_incoming_message(message):
    """
    Process incoming WhatsApp message
    """
    try:
        # Handle different message types
        message_type = message.get('type')
        
        if message_type == 'text':
            text_body = message.get('text', {}).get('body', '')
            logger.info(f"Received text message: {text_body}")
            
            # Process text message (e.g., booking queries, support)
            handle_text_message(message, text_body)
            
        elif message_type == 'button':
            button_text = message.get('button', {}).get('text', '')
            logger.info(f"Received button response: {button_text}")
            
            # Process button response
            handle_button_response(message, button_text)
            
    except Exception as e:
        logger.error(f"Error processing incoming message: {str(e)}")

def handle_text_message(message, text):
    """
    Handle incoming text messages
    """
    try:
        from_number = message.get('from')
        
        # Simple keyword-based responses
        text_lower = text.lower()
        
        if 'help' in text_lower or 'support' in text_lower:
            send_help_message(from_number)
        elif 'booking' in text_lower or 'book' in text_lower:
            send_booking_info(from_number)
        elif 'status' in text_lower:
            send_booking_status_help(from_number)
        else:
            send_default_response(from_number)
            
    except Exception as e:
        logger.error(f"Error handling text message: {str(e)}")

def handle_button_response(message, button_text):
    """
    Handle button responses
    """
    try:
        from_number = message.get('from')
        
        if button_text == 'View Bookings':
            send_user_bookings(from_number)
        elif button_text == 'Book Now':
            send_booking_link(from_number)
        elif button_text == 'Support':
            send_help_message(from_number)
            
    except Exception as e:
        logger.error(f"Error handling button response: {str(e)}")

def send_help_message(phone_number):
    """
    Send help message to user
    """
    try:
        from .twilio_whatsapp_service import TwilioWhatsAppService
        
        help_text = """🆘 *BookNJoy Support*

Here are the available commands:

📅 *Book Now* - Start a new booking
📋 *My Bookings* - View your bookings
❓ *Help* - Show this help message
📞 *Support* - Contact support

For booking assistance, visit our website or contact us directly.

Best regards,
BookNJoy Team"""
        
        service = TwilioWhatsAppService()
        service.send_test_message(phone_number, help_text)
        
    except Exception as e:
        logger.error(f"Error sending help message: {str(e)}")

def send_booking_info(phone_number):
    """
    Send booking information
    """
    try:
        from .twilio_whatsapp_service import TwilioWhatsAppService
        
        booking_text = """🏟️ *Book Your Turf*

To book a turf:
1. Visit our website
2. Select your preferred turf
3. Choose date and time
4. Complete payment

For immediate booking, contact us directly.

Best regards,
BookNJoy Team"""
        
        service = TwilioWhatsAppService()
        service.send_test_message(phone_number, booking_text)
        
    except Exception as e:
        logger.error(f"Error sending booking info: {str(e)}")

def send_booking_status_help(phone_number):
    """
    Send booking status help
    """
    try:
        from .twilio_whatsapp_service import TwilioWhatsAppService
        
        status_text = """📋 *Check Booking Status*

To check your booking status:
1. Visit our website
2. Go to "My Bookings"
3. View your booking details

Or reply with your booking ID for quick status check.

Best regards,
BookNJoy Team"""
        
        service = TwilioWhatsAppService()
        service.send_test_message(phone_number, status_text)
        
    except Exception as e:
        logger.error(f"Error sending booking status help: {str(e)}")

def send_default_response(phone_number):
    """
    Send default response for unrecognized messages
    """
    try:
        from .twilio_whatsapp_service import TwilioWhatsAppService
        
        default_text = """👋 *Welcome to BookNJoy!*

I didn't understand your message. Here are some things you can do:

📅 Book a turf
📋 Check your bookings
❓ Get help

Type *help* for more options.

Best regards,
BookNJoy Team"""
        
        service = TwilioWhatsAppService()
        service.send_test_message(phone_number, default_text)
        
    except Exception as e:
        logger.error(f"Error sending default response: {str(e)}")

def send_user_bookings(phone_number):
    """
    Send user's bookings (placeholder)
    """
    try:
        from .twilio_whatsapp_service import TwilioWhatsAppService
        
        bookings_text = """📋 *Your Bookings*

To view your bookings, please visit our website and log in to your account.

For immediate assistance, contact us directly.

Best regards,
BookNJoy Team"""
        
        service = TwilioWhatsAppService()
        service.send_test_message(phone_number, bookings_text)
        
    except Exception as e:
        logger.error(f"Error sending user bookings: {str(e)}")

def send_booking_link(phone_number):
    """
    Send booking link
    """
    try:
        from .twilio_whatsapp_service import TwilioWhatsAppService
        
        link_text = """🏟️ *Book Your Turf*

Visit our website to book your turf:
https://yourdomain.com/book/

For assistance, contact us directly.

Best regards,
BookNJoy Team"""
        
        service = TwilioWhatsAppService()
        service.send_test_message(phone_number, link_text)
        
    except Exception as e:
        logger.error(f"Error sending booking link: {str(e)}")
