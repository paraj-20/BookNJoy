# booking/email_service.py
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from .models import Payment, Booking
import logging

logger = logging.getLogger(__name__)

class EmailService:
    """Service class for handling email operations"""
    
    @staticmethod
    def send_payment_receipt(payment):
        """Send payment receipt email to user"""
        try:
            # Check if receipt email has already been sent for this payment
            if payment.meta and payment.meta.get('receipt_email_sent'):
                logger.info(f"Receipt email already sent for payment {payment.id}")
                return True
            
            if not payment.user.email:
                logger.warning(f"No email found for user {payment.user.username}")
                return False
            
            # Get all bookings associated with this payment
            bookings = payment.bookings.all()
            if not bookings.exists():
                logger.warning(f"No bookings found for payment {payment.id}")
                return False
            
            # Prepare email context
            context = {
                'user': payment.user,
                'payment': payment,
                'bookings': bookings,
                'total_amount': payment.amount,
                'payment_date': payment.updated_at,
                'receipt_number': payment.reference,
            }
            
            # Render email templates
            subject = f"Payment Receipt - {payment.reference}"
            html_message = render_to_string('booking/emails/payment_receipt.html', context)
            plain_message = render_to_string('booking/emails/payment_receipt.txt', context)
            
            print(f"DEBUG: Sending payment receipt email to {payment.user.email}")
            print(f"DEBUG: Subject: {subject}")
            print(f"DEBUG: Email settings - HOST: {settings.EMAIL_HOST}, PORT: {settings.EMAIL_PORT}")
            
            # Send email
            result = send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[payment.user.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            if result:
                # Mark that receipt email has been sent
                if not payment.meta:
                    payment.meta = {}
                payment.meta['receipt_email_sent'] = True
                payment.save(update_fields=['meta'])
                
                logger.info(f"Payment receipt sent successfully to {payment.user.email} for payment {payment.reference}")
                print(f"DEBUG: Payment receipt email sent successfully")
                return True
            else:
                logger.error(f"Payment receipt email failed to send to {payment.user.email}")
                print(f"DEBUG: Payment receipt email failed to send")
                return False
            
        except Exception as e:
            logger.error(f"Failed to send payment receipt email: {str(e)}")
            print(f"DEBUG: Error sending payment receipt email: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def send_booking_confirmation(booking):
        """Send unified booking confirmation email to both user and turf owner"""
        try:
            # Check if confirmation emails have already been sent for this booking
            # Note: Booking model doesn't have meta field, so we'll skip this check
            # In a production system, you might want to add a meta field or use a separate tracking table
            
            # Check if user has email
            if not booking.user.email:
                logger.warning(f"No email found for user {booking.user.username}")
                return False
            
            # Check if turf owner has email
            turf_owner_email = None
            if hasattr(booking.slot.turf, 'owner') and hasattr(booking.slot.turf.owner, 'email'):
                turf_owner_email = booking.slot.turf.owner.email
            
            # Prepare email context for user
            user_context = {
                'user': booking.user,
                'booking': booking,
                'turf': booking.slot.turf,
                'slot': booking.slot,
                'payment': booking.payment,
                'email_type': 'user_confirmation'
            }
            
            # Prepare email context for owner
            owner_context = {
                'user': booking.user,
                'booking': booking,
                'turf': booking.slot.turf,
                'slot': booking.slot,
                'payment': booking.payment,
                'email_type': 'owner_notification'
            }
            
            # Send unified email to user
            user_subject = f"🎯 Booking Confirmed - {booking.slot.turf.name} | BookNJoy"
            user_html_message = render_to_string('booking/emails/unified_booking_confirmation.html', user_context)
            user_plain_message = render_to_string('booking/emails/unified_booking_confirmation.txt', user_context)
            
            print(f"DEBUG: Sending unified booking confirmation email to user {booking.user.email}")
            
            user_result = send_mail(
                subject=user_subject,
                message=user_plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.user.email],
                html_message=user_html_message,
                fail_silently=False,
            )
            
            # Send unified email to turf owner if they have an email
            owner_result = True
            if turf_owner_email:
                owner_subject = f"🏟️ New Booking - {booking.slot.turf.name} | BookNJoy"
                owner_html_message = render_to_string('booking/emails/unified_booking_confirmation.html', owner_context)
                owner_plain_message = render_to_string('booking/emails/unified_booking_confirmation.txt', owner_context)
                
                print(f"DEBUG: Sending unified booking notification email to turf owner {turf_owner_email}")
                
                owner_result = send_mail(
                    subject=owner_subject,
                    message=owner_plain_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[turf_owner_email],
                    html_message=owner_html_message,
                    fail_silently=False,
                )
            
            if user_result and owner_result:
                # Note: Booking model doesn't have meta field, so we can't mark emails as sent
                # In a production system, you might want to add a meta field or use a separate tracking table
                
                logger.info(f"Unified booking confirmation emails sent successfully - User: {booking.user.email}, Owner: {turf_owner_email or 'No email'}")
                print(f"DEBUG: All unified booking confirmation emails sent successfully")
                return True
            else:
                logger.error(f"Some unified booking confirmation emails failed to send - User: {user_result}, Owner: {owner_result}")
                print(f"DEBUG: Some unified booking confirmation emails failed to send")
                return False
            
        except Exception as e:
            logger.error(f"Failed to send unified booking confirmation emails: {str(e)}")
            print(f"DEBUG: Error sending unified booking confirmation emails: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def send_payment_failed_notification(payment):
        """Send payment failed notification email to user"""
        try:
            if not payment.user.email:
                logger.warning(f"No email found for user {payment.user.username}")
                return False
            
            # Prepare email context
            context = {
                'user': payment.user,
                'payment': payment,
                'error_message': getattr(payment, 'error_message', 'Payment processing failed'),
            }
            
            # Render email templates
            subject = f"❌ Payment Failed - {payment.reference}"
            html_message = render_to_string('booking/emails/payment_failed.html', context)
            plain_message = render_to_string('booking/emails/payment_failed.txt', context)
            
            # Send email
            result = send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[payment.user.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            if result:
                logger.info(f"Payment failed notification sent to {payment.user.email} for payment {payment.reference}")
                return True
            else:
                logger.error(f"Payment failed notification failed to send to {payment.user.email}")
                return False
            
        except Exception as e:
            logger.error(f"Failed to send payment failed notification: {str(e)}")
            return False
    
    @staticmethod
    def send_booking_reminder(booking):
        """Send booking reminder email to user 24 hours before the booking"""
        try:
            if not booking.user.email:
                logger.warning(f"No email found for user {booking.user.username}")
                return False
            
            # Prepare email context
            context = {
                'user': booking.user,
                'booking': booking,
                'turf': booking.slot.turf,
                'slot': booking.slot,
                'email_type': 'reminder'
            }
            
            # Render email templates
            subject = f"⏰ Reminder: Your booking tomorrow at {booking.slot.turf.name}"
            html_message = render_to_string('booking/emails/booking_reminder.html', context)
            plain_message = render_to_string('booking/emails/booking_reminder.txt', context)
            
            # Send email
            result = send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.user.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            if result:
                logger.info(f"Booking reminder sent successfully to {booking.user.email} for booking {booking.id}")
                return True
            else:
                logger.error(f"Booking reminder failed to send to {booking.user.email}")
                return False
            
        except Exception as e:
            logger.error(f"Failed to send booking reminder: {str(e)}")
            return False
    
    @staticmethod
    def send_multiple_slots_confirmation(payment):
        """Send unified confirmation email for multiple slots in a single email"""
        try:
            if not payment.user.email:
                logger.warning(f"No email found for user {payment.user.username}")
                return False
            
            # Check if confirmation emails have already been sent for this payment
            if payment.meta and payment.meta.get('confirmation_emails_sent'):
                logger.info(f"Confirmation emails already sent for payment {payment.id}")
                return True
            
            # Get all bookings associated with this payment
            bookings = payment.bookings.all().select_related('slot', 'slot__turf')
            if not bookings.exists():
                logger.warning(f"No bookings found for payment {payment.id}")
                return False
            
            # Get unique turf (assuming all slots are from same turf)
            turf = bookings.first().slot.turf
            
            # Check if turf owner has email
            turf_owner_email = None
            if hasattr(turf, 'owner') and hasattr(turf.owner, 'email'):
                turf_owner_email = turf.owner.email
            
            # For multiple slots, we'll use the first booking as the main booking
            # and include all slots in the context
            main_booking = bookings.first()
            
            # Prepare email context for user
            user_context = {
                'user': payment.user,
                'booking': main_booking,
                'turf': turf,
                'slot': main_booking.slot,
                'payment': payment,
                'bookings': bookings,
                'total_amount': payment.amount,
                'email_type': 'user_confirmation'
            }
            
            # Prepare email context for owner
            owner_context = {
                'user': payment.user,
                'booking': main_booking,
                'turf': turf,
                'slot': main_booking.slot,
                'payment': payment,
                'bookings': bookings,
                'total_amount': payment.amount,
                'email_type': 'owner_notification'
            }
            
            # Send unified email to user
            user_subject = f"🎯 Multiple Slots Confirmed - {turf.name} | BookNJoy"
            user_html_message = render_to_string('booking/emails/unified_booking_confirmation.html', user_context)
            user_plain_message = render_to_string('booking/emails/unified_booking_confirmation.txt', user_context)
            
            print(f"DEBUG: Sending unified multiple slots confirmation email to user {payment.user.email}")
            
            user_result = send_mail(
                subject=user_subject,
                message=user_plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[payment.user.email],
                html_message=user_html_message,
                fail_silently=False,
            )
            
            # Send unified email to turf owner if they have an email
            owner_result = True
            if turf_owner_email:
                owner_subject = f"🏟️ Multiple Slots Booked - {turf.name} | BookNJoy"
                owner_html_message = render_to_string('booking/emails/unified_booking_confirmation.html', owner_context)
                owner_plain_message = render_to_string('booking/emails/unified_booking_confirmation.txt', owner_context)
                
                print(f"DEBUG: Sending unified multiple slots notification email to turf owner {turf_owner_email}")
                
                owner_result = send_mail(
                    subject=owner_subject,
                    message=owner_plain_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[turf_owner_email],
                    html_message=owner_html_message,
                    fail_silently=False,
                )
            
            if user_result and owner_result:
                # Mark that confirmation emails have been sent
                if not payment.meta:
                    payment.meta = {}
                payment.meta['confirmation_emails_sent'] = True
                payment.save(update_fields=['meta'])
                
                logger.info(f"Unified multiple slots confirmation emails sent successfully - User: {payment.user.email}, Owner: {turf_owner_email or 'No email'}")
                print(f"DEBUG: All unified multiple slots confirmation emails sent successfully")
                return True
            else:
                logger.error(f"Some unified multiple slots confirmation emails failed to send - User: {user_result}, Owner: {owner_result}")
                print(f"DEBUG: Some unified multiple slots confirmation emails failed to send")
                return False
            
        except Exception as e:
            logger.error(f"Failed to send unified multiple slots confirmation emails: {str(e)}")
            print(f"DEBUG: Error sending unified multiple slots confirmation emails: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
