# booking/payment_service.py
import uuid
import json
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from django.http import JsonResponse
from .models import Payment, Booking, Slot
from datetime import timedelta
from .phonepe_service import PhonePeService

# Check if PhonePe is properly configured
def is_phonepe_configured():
    """Check if PhonePe is properly configured with valid keys"""
    from .payment_config import is_phonepe_configured as check_phonepe
    return check_phonepe()

class PaymentService:
    """Service class for handling payment operations"""
    
    @staticmethod
    def create_payment_intent(booking, user):
        """Create a PhonePe payment request for a booking"""
        try:
            # Use PhonePe service to create payment request
            result = PhonePeService.create_payment_request(booking, user)
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def create_payment_intent_for_multiple(bookings, user, payment):
        """Create a PhonePe payment request for multiple bookings"""
        try:
            # Use PhonePe service to create payment request for multiple bookings
            result = PhonePeService.create_payment_request_for_multiple(bookings, user, payment)
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def confirm_payment(transaction_id):
        """Confirm a payment after successful completion"""
        try:
            # Use PhonePe service to confirm payment
            result = PhonePeService.confirm_payment(transaction_id)
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def cancel_payment(payment_id):
        """Cancel a pending payment"""
        try:
            payment = Payment.objects.get(id=payment_id)
            
            if payment.status == Payment.STATUS_PENDING:
                # Cancel payment
                payment.mark_cancelled()
                
                # Cancel related bookings
                bookings = payment.bookings.all()
                for booking in bookings:
                    booking.cancel_booking()
                
                return {
                    'success': True,
                    'payment': payment,
                    'bookings': bookings
                }
            else:
                return {
                    'success': False,
                    'error': 'Payment cannot be cancelled'
                }
                
        except Payment.DoesNotExist:
            return {
                'success': False,
                'error': 'Payment not found'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def process_webhook(payload, sig_header):
        """Process PhonePe webhook for real-time updates"""
        try:
            # Use PhonePe service to process webhook
            result = PhonePeService.process_webhook(payload, sig_header)
            return result
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    
    @staticmethod
    def cleanup_expired_payments():
        """Clean up expired payments and release slots"""
        try:
            expired_payments = Payment.objects.filter(
                status=Payment.STATUS_PENDING,
                expires_at__lte=timezone.now()
            )
            
            cleaned_count = 0
            for payment in expired_payments:
                payment.mark_expired()
                
                # Cancel related bookings
                bookings = payment.bookings.all()
                for booking in bookings:
                    booking.cancel_booking()
                
                cleaned_count += 1
            
            return {
                'success': True,
                'cleaned_count': cleaned_count
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def create_demo_payment(bookings, user, payment=None):
        """Create a demo payment for testing purposes"""
        try:
            # If no payment exists, create one
            if not payment:
                total_amount = sum(booking.price for booking in bookings)
                
                # For demo payments, simulate advance payment structure
                # Default to 30% advance payment
                from decimal import Decimal
                advance_percentage = Decimal('30.00')
                advance_amount = total_amount * (advance_percentage / Decimal('100'))
                venue_amount = total_amount - advance_amount
                
                payment = Payment.objects.create(
                    provider='demo',
                    amount=advance_amount,  # Amount paid online (advance)
                    currency='INR',
                    status=Payment.STATUS_SUCCESS,
                    reference=f"DEMO_{uuid.uuid4().hex[:16]}",
                    user=user,
                    external_payment_id=f"demo_{uuid.uuid4().hex[:8]}",
                    # Payment distribution fields
                    original_amount=total_amount,
                    payment_type='advance',
                    advance_percentage=advance_percentage,
                    advance_amount=advance_amount,
                    venue_amount=venue_amount
                )
            else:
                # Mark existing payment as successful and update distribution fields
                total_amount = sum(booking.price for booking in bookings)
                from decimal import Decimal
                advance_percentage = Decimal('30.00')
                advance_amount = total_amount * (advance_percentage / Decimal('100'))
                venue_amount = total_amount - advance_amount
                
                payment.provider = 'demo'
                payment.status = Payment.STATUS_SUCCESS
                payment.external_payment_id = f"demo_{uuid.uuid4().hex[:8]}"
                # Update payment distribution fields
                payment.original_amount = total_amount
                payment.payment_type = 'advance'
                payment.advance_percentage = advance_percentage
                payment.advance_amount = advance_amount
                payment.venue_amount = venue_amount
                payment.amount = advance_amount  # Update amount to advance amount
                payment.save()
            
            # Update all related bookings
            for booking in bookings:
                booking.payment = payment
                booking.status = Booking.STATUS_PAID
                booking.save()
            
            # Send confirmation emails
            try:
                from .email_service import EmailService
                
                # Check if this is a single booking or multiple bookings
                if len(bookings) == 1:
                    # Single booking - send individual emails
                    booking = bookings[0]
                    
                    # Send payment receipt email
                    EmailService.send_payment_receipt(payment)
                    
                    # Send booking confirmation email (includes owner notification)
                    EmailService.send_booking_confirmation(booking)
                    
                    # Send booking confirmation SMS
                    try:
                        from .sms_service import send_booking_confirmation_sms
                        sms_success = send_booking_confirmation_sms(booking)
                        if sms_success:
                            print(f"DEBUG: Sent booking confirmation SMS for demo payment")
                        else:
                            print(f"DEBUG: SMS sending failed for demo payment (non-critical)")
                    except Exception as sms_error:
                        print(f"DEBUG: SMS error in demo payment (non-critical): {sms_error}")
                    
                    # Send WhatsApp confirmation message
                    try:
                        from .twilio_whatsapp_service import TwilioWhatsAppService
                        whatsapp_service = TwilioWhatsAppService()
                        
                        # Get user phone number from profile
                        user_phone = None
                        if hasattr(booking.user, 'profile') and booking.user.profile.phone:
                            user_phone = booking.user.profile.phone
                        
                        if user_phone:
                            whatsapp_success = whatsapp_service.send_booking_confirmation(booking, user_phone)
                            if whatsapp_success:
                                print(f"DEBUG: Sent Twilio WhatsApp booking confirmation for demo payment")
                            else:
                                print(f"DEBUG: Twilio WhatsApp sending failed for demo payment (non-critical)")
                        else:
                            print(f"DEBUG: No phone number found for WhatsApp notification")
                            
                    except Exception as whatsapp_error:
                        print(f"DEBUG: Twilio WhatsApp error in demo payment (non-critical): {whatsapp_error}")
                    
                    print(f"DEBUG: Sent individual booking confirmation emails for demo payment")
                else:
                    # Multiple bookings - send multiple slots confirmation email
                    EmailService.send_multiple_slots_confirmation(payment)
                    
                    # Send WhatsApp confirmation for multiple bookings
                    try:
                        from .twilio_whatsapp_service import TwilioWhatsAppService
                        whatsapp_service = TwilioWhatsAppService()
                        
                        # Get user phone number from profile
                        user_phone = None
                        if hasattr(user, 'profile') and user.profile.phone:
                            user_phone = user.profile.phone
                        
                        if user_phone:
                            whatsapp_success = whatsapp_service.send_multiple_bookings_confirmation(bookings, user_phone, payment)
                            if whatsapp_success:
                                print(f"DEBUG: Sent Twilio WhatsApp multiple bookings confirmation for demo payment")
                            else:
                                print(f"DEBUG: Twilio WhatsApp sending failed for multiple bookings (non-critical)")
                        else:
                            print(f"DEBUG: No phone number found for WhatsApp notification")
                            
                    except Exception as whatsapp_error:
                        print(f"DEBUG: Twilio WhatsApp error in multiple bookings demo payment (non-critical): {whatsapp_error}")
                    
                    print(f"DEBUG: Sent multiple slots confirmation email for demo payment")
                    
            except Exception as email_error:
                # Log email error but don't fail the payment
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to send confirmation emails: {str(email_error)}")
                print(f"DEBUG: Email error in demo payment: {str(email_error)}")
            
            return {
                'success': True,
                'payment': payment,
                'bookings': bookings,
                'message': 'Demo payment completed successfully'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'demo_error'
            }
    
    @staticmethod
    def create_demo_payment_multiple(slots_data, user, payment=None):
        """Create a demo payment for multiple slots"""
        try:
            # If no payment exists, create one
            if not payment:
                total_amount = sum(slot['price'] for slot in slots_data)
                
                # For demo payments, simulate advance payment structure
                # Default to 30% advance payment
                from decimal import Decimal
                advance_percentage = Decimal('30.00')
                advance_amount = total_amount * (advance_percentage / Decimal('100'))
                venue_amount = total_amount - advance_amount
                
                payment = Payment.objects.create(
                    provider='demo',
                    amount=advance_amount,  # Amount paid online (advance)
                    currency='INR',
                    status=Payment.STATUS_SUCCESS,
                    reference=f"DEMO_{uuid.uuid4().hex[:16]}",
                    user=user,
                    external_payment_id=f"demo_{uuid.uuid4().hex[:8]}",
                    # Payment distribution fields
                    original_amount=total_amount,
                    payment_type='advance',
                    advance_percentage=advance_percentage,
                    advance_amount=advance_amount,
                    venue_amount=venue_amount
                )
            else:
                # Mark existing payment as successful and update distribution fields
                total_amount = sum(slot['price'] for slot in slots_data)
                from decimal import Decimal
                advance_percentage = Decimal('30.00')
                advance_amount = total_amount * (advance_percentage / Decimal('100'))
                venue_amount = total_amount - advance_amount
                
                payment.provider = 'demo'
                payment.status = Payment.STATUS_SUCCESS
                payment.external_payment_id = f"demo_{uuid.uuid4().hex[:8]}"
                # Update payment distribution fields
                payment.original_amount = total_amount
                payment.payment_type = 'advance'
                payment.advance_percentage = advance_percentage
                payment.advance_amount = advance_amount
                payment.venue_amount = venue_amount
                payment.amount = advance_amount  # Update amount to advance amount
                payment.save()
            
            # Create bookings for all slots
            bookings = []
            for slot_data in slots_data:
                try:
                    slot = Slot.objects.get(id=slot_data['id'])
                    if slot.is_available:
                        booking = Booking.objects.create(
                            user=user,
                            slot=slot,
                            price=slot_data['price'],
                            status=Booking.STATUS_PAID
                        )
                        booking.payment = payment
                        booking.save()
                        bookings.append(booking)
                except Slot.DoesNotExist:
                    continue
            
            # Link bookings to payment
            payment.bookings.set(bookings)
            
            # Send confirmation emails
            try:
                from .email_service import EmailService
                
                # Send payment receipt email
                EmailService.send_payment_receipt(payment)
                
                # Send multiple slots confirmation email (includes owner notification)
                EmailService.send_multiple_slots_confirmation(payment)
                
                # Send booking confirmation SMS for each booking
                try:
                    from .sms_service import send_booking_confirmation_sms
                    for booking in bookings:
                        sms_success = send_booking_confirmation_sms(booking)
                        if sms_success:
                            print(f"DEBUG: Sent booking confirmation SMS for demo payment - Booking {booking.id}")
                        else:
                            print(f"DEBUG: SMS sending failed for demo payment - Booking {booking.id} (non-critical)")
                except Exception as sms_error:
                    print(f"DEBUG: SMS error in demo payment (non-critical): {sms_error}")
                
                print(f"DEBUG: Sent multiple slots confirmation emails for demo payment")
                    
            except Exception as email_error:
                # Log email error but don't fail the payment
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to send confirmation emails: {str(email_error)}")
            
            return {
                'success': True,
                'payment': payment,
                'bookings': bookings,
                'message': 'Demo payment completed successfully'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'demo_error'
            }
    
    @staticmethod
    def create_payment_intent_multiple(slots_data, user, total_amount, promo_code=None, promo_discount=0, original_amount=None):
        """Create a payment request for multiple slots"""
        try:
            # Calculate final amount after discount
            final_amount = total_amount - promo_discount
            
            # Create payment record
            payment = Payment.objects.create(
                provider='phonepe',
                amount=final_amount,
                currency='INR',
                status=Payment.STATUS_PENDING,
                reference=f"PP_{uuid.uuid4().hex[:16]}",
                user=user,
                promo_code=promo_code or '',
                promo_discount_amount=promo_discount,
                original_amount=original_amount or total_amount
            )
            
            # Create pending bookings
            bookings = []
            for slot_data in slots_data:
                try:
                    slot = Slot.objects.get(id=slot_data['id'])
                    if slot.is_available:
                        booking = Booking.objects.create(
                            user=user,
                            slot=slot,
                            price=slot_data['price'],
                            status=Booking.STATUS_PENDING
                        )
                        booking.payment = payment
                        booking.save()
                        bookings.append(booking)
                except Slot.DoesNotExist:
                    continue
            
            # Link bookings to payment
            payment.bookings.set(bookings)
            
            # Use PhonePe service to create payment request
            result = PhonePeService.create_payment_request_for_slots(
                None, user, final_amount, 'full', promo_code, promo_discount
            )
            
            if result['success']:
                # Update payment with PhonePe transaction ID
                payment.external_payment_id = result['transaction_id']
                payment.meta = result['meta']
                payment.save()
                
                return {
                    'success': True,
                    'payment': payment,
                    'bookings': bookings,
                    'payment_url': result['payment_url'],
                    'transaction_id': result['transaction_id'],
                    'turf': bookings[0].slot.turf if bookings else None,
                    'unit': bookings[0].slot.unit if bookings else None
                }
            else:
                return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'phonepe_error'
            }
    
    @staticmethod
    def get_payment_status(payment_id):
        """Get real-time payment status from PhonePe"""
        try:
            # Use PhonePe service to get payment status
            result = PhonePeService.get_payment_status(payment_id)
            return result
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
