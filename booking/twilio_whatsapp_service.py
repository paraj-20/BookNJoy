# booking/twilio_whatsapp_service.py
import logging
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta
import re

logger = logging.getLogger(__name__)

try:
    from twilio.rest import Client
    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False
    logger.warning("Twilio SDK not installed. Run: pip install twilio")

class TwilioWhatsAppService:
    """
    WhatsApp service for sending booking confirmations and notifications using Twilio WhatsApp API
    """
    
    def __init__(self):
        if not TWILIO_AVAILABLE:
            self.enabled = False
            logger.error("Twilio SDK not available. Please install: pip install twilio")
            return
            
        # Get Twilio credentials from settings
        self.account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', '')
        self.auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', '')
        self.whatsapp_number = getattr(settings, 'TWILIO_WHATSAPP_NUMBER', 'whatsapp:+14155238886')  # Sandbox number
        
        # Initialize Twilio client
        if self.account_sid and self.auth_token:
            try:
                self.client = Client(self.account_sid, self.auth_token)
                self.enabled = True
                logger.info("Twilio WhatsApp service initialized successfully")
            except Exception as e:
                self.enabled = False
                logger.error(f"Failed to initialize Twilio client: {str(e)}")
        else:
            self.enabled = False
            logger.error("Twilio credentials not configured")
    
    def send_booking_confirmation(self, booking, user_phone):
        """
        Send booking confirmation via Twilio WhatsApp API
        """
        if not self.enabled:
            logger.warning("Twilio WhatsApp service not enabled")
            return False
            
        try:
            # Format phone number
            phone = self._format_phone_number(user_phone)
            if not phone:
                logger.error(f"Invalid phone number: {user_phone}")
                return False
                
            # Create message content
            message = self._create_booking_confirmation_message(booking)
            
            # Send message
            return self._send_message(phone, message)
            
        except Exception as e:
            logger.error(f"Error sending Twilio WhatsApp booking confirmation: {str(e)}")
            return False
    
    def send_payment_success(self, booking, user_phone, payment_details=None):
        """
        Send payment success notification via Twilio WhatsApp API
        """
        if not self.enabled:
            logger.warning("Twilio WhatsApp service not enabled")
            return False
            
        try:
            phone = self._format_phone_number(user_phone)
            if not phone:
                return False
                
            message = self._create_payment_success_message(booking, payment_details)
            return self._send_message(phone, message)
            
        except Exception as e:
            logger.error(f"Error sending Twilio WhatsApp payment success: {str(e)}")
            return False
    
    def send_booking_reminder(self, booking, user_phone):
        """
        Send booking reminder via Twilio WhatsApp API
        """
        if not self.enabled:
            logger.warning("Twilio WhatsApp service not enabled")
            return False
            
        try:
            phone = self._format_phone_number(user_phone)
            if not phone:
                return False
                
            message = self._create_booking_reminder_message(booking)
            return self._send_message(phone, message)
            
        except Exception as e:
            logger.error(f"Error sending Twilio WhatsApp reminder: {str(e)}")
            return False
    
    def send_booking_cancellation(self, booking, user_phone):
        """
        Send booking cancellation notification via Twilio WhatsApp API
        """
        if not self.enabled:
            logger.warning("Twilio WhatsApp service not enabled")
            return False
            
        try:
            phone = self._format_phone_number(user_phone)
            if not phone:
                return False
                
            message = self._create_booking_cancellation_message(booking)
            return self._send_message(phone, message)
            
        except Exception as e:
            logger.error(f"Error sending Twilio WhatsApp cancellation: {str(e)}")
            return False
    
    def send_multiple_bookings_confirmation(self, bookings, user_phone, payment):
        """
        Send multiple bookings confirmation via Twilio WhatsApp API
        """
        if not self.enabled:
            logger.warning("Twilio WhatsApp service not enabled")
            return False
            
        try:
            phone = self._format_phone_number(user_phone)
            if not phone:
                return False
                
            message = self._create_multiple_bookings_message(bookings, payment)
            return self._send_message(phone, message)
            
        except Exception as e:
            logger.error(f"Error sending Twilio WhatsApp multiple bookings confirmation: {str(e)}")
            return False
    
    def send_owner_booking_notification(self, booking):
        """
        Send booking notification to turf owner via Twilio WhatsApp API
        """
        if not self.enabled:
            logger.warning("Twilio WhatsApp service not enabled")
            return False
            
        try:
            # Get owner phone number
            owner_phone = None
            if hasattr(booking.slot.turf, 'owner') and hasattr(booking.slot.turf.owner, 'profile'):
                owner_phone = booking.slot.turf.owner.profile.phone
            
            if not owner_phone:
                logger.warning("Owner phone number not found")
                return False
                
            phone = self._format_phone_number(owner_phone)
            if not phone:
                return False
                
            message = self._create_owner_booking_notification_message(booking)
            return self._send_message(phone, message)
            
        except Exception as e:
            logger.error(f"Error sending Twilio WhatsApp owner notification: {str(e)}")
            return False
    
    def send_test_message(self, phone, message="Test message from BookNJoy"):
        """
        Send a test message via Twilio WhatsApp API
        """
        if not self.enabled:
            logger.warning("Twilio WhatsApp service not enabled")
            return False
            
        try:
            formatted_phone = self._format_phone_number(phone)
            if not formatted_phone:
                return False
                
            return self._send_message(formatted_phone, message)
            
        except Exception as e:
            logger.error(f"Error sending Twilio WhatsApp test message: {str(e)}")
            return False
    
    def _format_phone_number(self, phone):
        """
        Format phone number for Twilio WhatsApp API
        """
        if not phone:
            return None
            
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        
        # Handle different phone number formats
        if digits.startswith('91') and len(digits) == 12:
            # Indian number with country code
            return f"whatsapp:+{digits}"
        elif len(digits) == 10:
            # Indian number without country code
            return f"whatsapp:+91{digits}"
        elif digits.startswith('1') and len(digits) == 11:
            # US number
            return f"whatsapp:+{digits}"
        elif len(digits) >= 10:
            # Other international numbers
            return f"whatsapp:+{digits}"
        else:
            logger.error(f"Invalid phone number format: {phone}")
            return None
    
    def _send_message(self, phone, message):
        """
        Send message via Twilio WhatsApp API
        """
        try:
            message_obj = self.client.messages.create(
                body=message,
                from_=self.whatsapp_number,
                to=phone
            )
            
            logger.info(f"Twilio WhatsApp message sent successfully to {phone}. Message SID: {message_obj.sid}")
            return True
            
        except Exception as e:
            logger.error(f"Twilio WhatsApp API error: {str(e)}")
            return False
    
    def _create_booking_confirmation_message(self, booking):
        """
        Create booking confirmation message
        """
        slot = booking.slot
        turf = slot.turf
        
        # Format date and time
        date_str = slot.date.strftime('%B %d, %Y')
        start_time_str = slot.start_time.strftime('%I:%M %p')
        end_time_str = slot.end_time.strftime('%I:%M %p')
        
        message = f"""✅ *Booking Confirmed!*

🎉 *Your booking is confirmed*
📅 *Date:* {date_str}
⏰ *Time:* {start_time_str} - {end_time_str}
🏟️ *Turf:* {turf.name}
📍 *Location:* {turf.location}, {turf.city}
💰 *Amount:* ₹{booking.price}
🆔 *Booking ID:* #{booking.id}

Your booking is confirmed! We look forward to seeing you at the turf.

For any queries, please contact us.

Best regards,
BookNJoy Team"""
        
        return message
    
    def _create_payment_success_message(self, booking, payment_details=None):
        """
        Create payment success message
        """
        slot = booking.slot
        turf = slot.turf
        
        # Format date and time
        date_str = slot.date.strftime('%B %d, %Y')
        start_time_str = slot.start_time.strftime('%I:%M %p')
        end_time_str = slot.end_time.strftime('%I:%M %p')
        
        # Payment details
        payment_info = ""
        if payment_details:
            payment_info = f"💳 *Payment Method:* {payment_details.get('method', 'Online')}\n"
            if payment_details.get('transaction_id'):
                payment_info += f"🆔 *Transaction ID:* {payment_details['transaction_id']}\n"
        
        message = f"""✅ *Payment Successful!*

🎉 *Booking Confirmed*
📅 *Date:* {date_str}
⏰ *Time:* {start_time_str} - {end_time_str}
🏟️ *Turf:* {turf.name}
📍 *Location:* {turf.location}, {turf.city}
💰 *Amount Paid:* ₹{booking.price}
🆔 *Booking ID:* #{booking.id}

{payment_info}Your booking is now confirmed! We look forward to seeing you at the turf.

For any queries, please contact us.

Best regards,
BookNJoy Team"""
        
        return message
    
    def _create_booking_reminder_message(self, booking):
        """
        Create booking reminder message
        """
        slot = booking.slot
        turf = slot.turf
        
        # Format date and time
        date_str = slot.date.strftime('%B %d, %Y')
        start_time_str = slot.start_time.strftime('%I:%M %p')
        end_time_str = slot.end_time.strftime('%I:%M %p')
        
        message = f"""⏰ *Booking Reminder*

📅 *Date:* {date_str}
⏰ *Time:* {start_time_str} - {end_time_str}
🏟️ *Turf:* {turf.name}
📍 *Location:* {turf.location}, {turf.city}
🆔 *Booking ID:* #{booking.id}

Don't forget! Your booking is scheduled for tomorrow. Please arrive 10 minutes early.

For any queries, please contact us.

Best regards,
BookNJoy Team"""
        
        return message
    
    def _create_booking_cancellation_message(self, booking):
        """
        Create booking cancellation message
        """
        slot = booking.slot
        turf = slot.turf
        
        # Format date and time
        date_str = slot.date.strftime('%B %d, %Y')
        start_time_str = slot.start_time.strftime('%I:%M %p')
        end_time_str = slot.end_time.strftime('%I:%M %p')
        
        message = f"""❌ *Booking Cancelled*

📅 *Date:* {date_str}
⏰ *Time:* {start_time_str} - {end_time_str}
🏟️ *Turf:* {turf.name}
🆔 *Booking ID:* #{booking.id}

Your booking has been cancelled. If you paid online, the refund will be processed within 3-5 business days.

For any queries, please contact us.

Best regards,
BookNJoy Team"""
        
        return message
    
    def _create_multiple_bookings_message(self, bookings, payment):
        """
        Create multiple bookings confirmation message
        """
        if not bookings:
            return "No bookings found"
        
        # Get turf info from first booking
        turf = bookings[0].slot.turf
        
        # Create booking details
        booking_details = ""
        total_amount = 0
        
        for i, booking in enumerate(bookings, 1):
            slot = booking.slot
            date_str = slot.date.strftime('%B %d, %Y')
            start_time_str = slot.start_time.strftime('%I:%M %p')
            end_time_str = slot.end_time.strftime('%I:%M %p')
            
            booking_details += f"{i}. 📅 {date_str} | ⏰ {start_time_str}-{end_time_str} | ₹{booking.price}\n"
            total_amount += booking.price
        
        message = f"""✅ *Multiple Bookings Confirmed!*

🎉 *Your bookings are confirmed*
🏟️ *Turf:* {turf.name}
📍 *Location:* {turf.location}, {turf.city}

📋 *Booking Details:*
{booking_details}
💰 *Total Amount:* ₹{total_amount}
🆔 *Payment Reference:* {payment.reference}

All your bookings are confirmed! We look forward to seeing you at the turf.

For any queries, please contact us.

Best regards,
BookNJoy Team"""
        
        return message
    
    def _create_owner_booking_notification_message(self, booking):
        """
        Create owner booking notification message
        """
        slot = booking.slot
        turf = slot.turf
        
        # Format date and time
        date_str = slot.date.strftime('%B %d, %Y')
        start_time_str = slot.start_time.strftime('%I:%M %p')
        end_time_str = slot.end_time.strftime('%I:%M %p')
        
        # Get customer details
        customer_name = booking.user.get_full_name() or booking.user.username
        customer_phone = ""
        if hasattr(booking.user, 'profile') and booking.user.profile.phone:
            customer_phone = f"📞 *Customer Phone:* {booking.user.profile.phone}\n"
        
        message = f"""🏟️ *New Booking Alert!*

📅 *Date:* {date_str}
⏰ *Time:* {start_time_str} - {end_time_str}
🏟️ *Turf:* {turf.name}
👤 *Customer:* {customer_name}
{customer_phone}💰 *Amount:* ₹{booking.price}
🆔 *Booking ID:* #{booking.id}

A new booking has been confirmed for your turf! Please ensure the facility is ready for the customer.

For any queries, please contact us.

Best regards,
BookNJoy Team"""
        
        return message
