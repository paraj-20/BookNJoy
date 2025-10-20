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
            print(f"DEBUG: Email backend: {settings.EMAIL_BACKEND}")
            print(f"DEBUG: From email: {settings.DEFAULT_FROM_EMAIL}")
            
            # Send email with better error handling
            try:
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
                    
            except Exception as smtp_error:
                logger.error(f"SMTP error sending payment receipt email: {str(smtp_error)}")
                print(f"DEBUG: SMTP error sending payment receipt email: {str(smtp_error)}")
                
                # Try to send a simple text email as fallback
                try:
                    simple_result = send_mail(
                        subject=subject,
                        message=f"Payment Receipt for {payment.reference}\n\nAmount: ₹{payment.amount}\nDate: {payment.updated_at}\n\nThank you for your booking!",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[payment.user.email],
                        fail_silently=False,
                    )
                    
                    if simple_result:
                        logger.info(f"Simple payment receipt sent successfully to {payment.user.email}")
                        print(f"DEBUG: Simple payment receipt email sent successfully")
                        
                        # Mark that receipt email has been sent
                        if not payment.meta:
                            payment.meta = {}
                        payment.meta['receipt_email_sent'] = True
                        payment.save(update_fields=['meta'])
                        return True
                    else:
                        logger.error(f"Simple payment receipt email also failed")
                        print(f"DEBUG: Simple payment receipt email also failed")
                        return False
                        
                except Exception as fallback_error:
                    logger.error(f"Fallback email also failed: {str(fallback_error)}")
                    print(f"DEBUG: Fallback email also failed: {str(fallback_error)}")
                    return False
            
        except Exception as e:
            logger.error(f"Failed to send payment receipt email: {str(e)}")
            print(f"DEBUG: Error sending payment receipt email: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def send_booking_confirmation(booking):
        """Send NEW BOOKING notification email ONLY to turf owner (NO confirmation emails to users)"""
        try:
            # Check if turf owner has email
            turf_owner_email = None
            if hasattr(booking.slot.turf, 'owner') and hasattr(booking.slot.turf.owner, 'email'):
                turf_owner_email = booking.slot.turf.owner.email
            
            # Only send email to turf owner if they have an email
            if turf_owner_email:
                # Prepare email context for owner
                owner_context = {
                    'user': booking.user,
                    'booking': booking,
                    'turf': booking.slot.turf,
                    'slot': booking.slot,
                    'payment': booking.payment,
                    'email_type': 'owner_notification'
                }
                
                owner_subject = f"New Booking - {booking.slot.turf.name} | BookNJoy"
                owner_html_message = render_to_string('booking/emails/unified_booking_confirmation.html', owner_context)
                owner_plain_message = render_to_string('booking/emails/unified_booking_confirmation.txt', owner_context)
                
                print(f"DEBUG: Sending booking notification email to turf owner {turf_owner_email}")
                
                try:
                    owner_result = send_mail(
                        subject=owner_subject,
                        message=owner_plain_message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[turf_owner_email],
                        html_message=owner_html_message,
                        fail_silently=False,
                    )
                    print(f"DEBUG: Owner email send result: {owner_result}")
                    
                    if owner_result:
                        logger.info(f"Booking notification email sent successfully to turf owner {turf_owner_email}")
                        print(f"DEBUG: Owner notification email sent successfully")
                        print(f"DEBUG: Email details - Subject: {owner_subject}")
                        print(f"DEBUG: Email details - Recipient: {turf_owner_email}")
                        print(f"DEBUG: Email details - From: {settings.DEFAULT_FROM_EMAIL}")
                        return True
                    else:
                        logger.error(f"Failed to send booking notification email to turf owner {turf_owner_email}")
                        print(f"DEBUG: Owner notification email failed to send")
                        return False
                        
                except Exception as owner_email_error:
                    logger.error(f"Error sending owner notification email: {str(owner_email_error)}")
                    print(f"DEBUG: Error sending owner email: {str(owner_email_error)}")
                    print(f"DEBUG: Email details - Subject: {owner_subject}")
                    print(f"DEBUG: Email details - Recipient: {turf_owner_email}")
                    print(f"DEBUG: Email details - From: {settings.DEFAULT_FROM_EMAIL}")
                    return False
            else:
                print(f"DEBUG: No turf owner email found, skipping owner notification")
                logger.warning(f"No email found for turf owner of {booking.slot.turf.name}")
                return True  # Return True since this is not an error condition
            
        except Exception as e:
            logger.error(f"Failed to send booking notification email: {str(e)}")
            print(f"DEBUG: Error sending booking notification email: {str(e)}")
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
        """Send NEW BOOKING notification email ONLY to turf owner for multiple slots (NO confirmation emails to users)"""
        try:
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
            
            # Only send email to turf owner if they have an email
            if turf_owner_email:
                # For multiple slots, we'll use the first booking as the main booking
                # and include all slots in the context
                main_booking = bookings.first()
                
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
                
                owner_subject = f"Multiple Slots Booked - {turf.name} | BookNJoy"
                owner_html_message = render_to_string('booking/emails/unified_booking_confirmation.html', owner_context)
                owner_plain_message = render_to_string('booking/emails/unified_booking_confirmation.txt', owner_context)
                
                print(f"DEBUG: Sending multiple slots notification email to turf owner {turf_owner_email}")
                
                try:
                    owner_result = send_mail(
                        subject=owner_subject,
                        message=owner_plain_message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[turf_owner_email],
                        html_message=owner_html_message,
                        fail_silently=False,
                    )
                    print(f"DEBUG: Owner email send result: {owner_result}")
                    
                    if owner_result:
                        logger.info(f"Multiple slots notification email sent successfully to turf owner {turf_owner_email}")
                        print(f"DEBUG: Owner notification email sent successfully")
                        return True
                    else:
                        logger.error(f"Failed to send multiple slots notification email to turf owner {turf_owner_email}")
                        print(f"DEBUG: Owner notification email failed to send")
                        return False
                        
                except Exception as owner_email_error:
                    logger.error(f"Error sending owner notification email: {str(owner_email_error)}")
                    print(f"DEBUG: Error sending owner email: {str(owner_email_error)}")
                    return False
            else:
                print(f"DEBUG: No turf owner email found, skipping owner notification")
                logger.warning(f"No email found for turf owner of {turf.name}")
                return True  # Return True since this is not an error condition
            
        except Exception as e:
            logger.error(f"Failed to send multiple slots notification email: {str(e)}")
            print(f"DEBUG: Error sending multiple slots notification email: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def test_email_configuration():
        """Test email configuration and send a test email"""
        try:
            print("=== EMAIL CONFIGURATION TEST ===")
            print(f"EMAIL_BACKEND: {settings.EMAIL_BACKEND}")
            print(f"EMAIL_HOST: {settings.EMAIL_HOST}")
            print(f"EMAIL_PORT: {settings.EMAIL_PORT}")
            print(f"EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
            print(f"EMAIL_HOST_USER: {settings.EMAIL_HOST_USER}")
            print(f"DEFAULT_FROM_EMAIL: {settings.DEFAULT_FROM_EMAIL}")
            print()
            
            # Test sending a simple email
            test_subject = "Test Email from BookNJoy"
            test_message = "This is a test email to verify email configuration."
            
            print(f"Sending test email to: {settings.EMAIL_HOST_USER}")
            
            result = send_mail(
                subject=test_subject,
                message=test_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.EMAIL_HOST_USER],
                fail_silently=False,
            )
            
            if result:
                print("✅ Test email sent successfully!")
                return True
            else:
                print("❌ Test email failed to send")
                return False
                
        except Exception as e:
            print(f"❌ Error testing email: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
