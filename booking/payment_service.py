# booking/payment_service.py
import stripe
import uuid
import json
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from django.http import JsonResponse
from .models import Payment, Booking, Slot
from datetime import timedelta

# Configure Stripe
stripe.api_key = getattr(settings, 'STRIPE_SECRET_KEY', '')
STRIPE_WEBHOOK_SECRET = getattr(settings, 'STRIPE_WEBHOOK_SECRET', '')

# Check if Stripe is properly configured
def is_stripe_configured():
    """Check if Stripe is properly configured with valid keys"""
    if not stripe.api_key or stripe.api_key == 'sk_test_your_secret_key_here':
        return False
    return True

class PaymentService:
    """Service class for handling payment operations"""
    
    @staticmethod
    def create_payment_intent(booking, user):
        """Create a Stripe payment intent for a booking"""
        try:
            # Create payment record
            payment = Payment.objects.create(
                provider='stripe',
                amount=booking.price,
                currency='INR',
                status=Payment.STATUS_PENDING,
                reference=f"bk_{uuid.uuid4().hex[:16]}",
                user=user
            )
            
            # Set expiry time (7 minutes)
            payment.set_expiry(minutes=7)
            
            # Create Stripe payment intent
            intent = stripe.PaymentIntent.create(
                amount=int(booking.price * 100),  # Convert to cents
                currency='inr',
                metadata={
                    'booking_id': booking.id,
                    'payment_id': payment.id,
                    'reference': payment.reference,
                    'turf_name': booking.slot.turf.name,
                    'slot_date': booking.slot.date.isoformat(),
                    'slot_time': f"{booking.slot.start_time}-{booking.slot.end_time}"
                },
                description=f"Turf booking: {booking.slot.turf.name} - {booking.slot.date} {booking.slot.start_time}-{booking.slot.end_time}",
                receipt_email=user.email if user.email else None,
                automatic_payment_methods={
                    'enabled': True,
                },
                expires_at=int((timezone.now() + timedelta(minutes=7)).timestamp())
            )
            
            # Update payment with Stripe payment intent ID
            payment.external_payment_id = intent.id
            payment.meta = {
                'stripe_payment_intent_id': intent.id,
                'client_secret': intent.client_secret,
                'amount_received': intent.amount_received,
                'currency': intent.currency,
                'status': intent.status
            }
            payment.save()
            
            return {
                'success': True,
                'payment': payment,
                'client_secret': intent.client_secret,
                'payment_intent_id': intent.id
            }
            
        except stripe.error.StripeError as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'stripe_error'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def create_payment_intent_for_multiple(bookings, user, payment):
        """Create a Stripe payment intent for multiple bookings"""
        try:
            # Calculate total amount
            total_amount = sum(booking.price for booking in bookings)
            
            # Create metadata for all bookings
            metadata = {
                'payment_id': payment.id,
                'reference': payment.reference,
                'booking_count': len(bookings),
                'turf_names': ', '.join(set(booking.slot.turf.name for booking in bookings)),
                'total_amount': str(total_amount)
            }
            
            # Add individual booking details
            for i, booking in enumerate(bookings):
                metadata[f'booking_{i}_id'] = booking.id
                metadata[f'booking_{i}_turf'] = booking.slot.turf.name
                metadata[f'booking_{i}_date'] = booking.slot.date.isoformat()
                metadata[f'booking_{i}_time'] = f"{booking.slot.start_time}-{booking.slot.end_time}"
            
            # Create Stripe payment intent
            intent = stripe.PaymentIntent.create(
                amount=int(total_amount * 100),  # Convert to cents
                currency='inr',
                metadata=metadata,
                description=f"Multiple turf bookings - {len(bookings)} slots",
                receipt_email=user.email if user.email else None,
                automatic_payment_methods={
                    'enabled': True,
                },
                expires_at=int((timezone.now() + timedelta(minutes=7)).timestamp())
            )
            
            return {
                'success': True,
                'payment_intent_id': intent.id,
                'client_secret': intent.client_secret,
                'meta': {
                    'stripe_payment_intent_id': intent.id,
                    'client_secret': intent.client_secret,
                    'amount_received': intent.amount_received,
                    'currency': intent.currency,
                    'status': intent.status
                }
            }
            
        except stripe.error.StripeError as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'stripe_error'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def confirm_payment(payment_intent_id):
        """Confirm a payment after successful completion"""
        try:
            # Retrieve payment intent from Stripe
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            
            if intent.status == 'succeeded':
                # Find the payment record
                payment = Payment.objects.filter(
                    external_payment_id=payment_intent_id
                ).first()
                
                if payment and payment.status == Payment.STATUS_PENDING:
                    # Mark payment as successful
                    payment.mark_success(payment_intent_id)
                    
                    # Update all related bookings
                    bookings = payment.bookings.all()
                    for booking in bookings:
                        booking.mark_paid(payment)
                    
                    # Send payment receipt and booking confirmation emails
                    try:
                        from .email_service import EmailService
                        
                        # Send payment receipt email
                        EmailService.send_payment_receipt(payment)
                        
                        # Send multiple slots confirmation email instead of individual emails
                        EmailService.send_multiple_slots_confirmation(payment)
                        
                    except Exception as email_error:
                        # Log email error but don't fail the payment confirmation
                        import logging
                        logger = logging.getLogger(__name__)
                        logger.error(f"Failed to send confirmation emails: {str(email_error)}")
                    
                    return {
                        'success': True,
                        'payment': payment,
                        'bookings': bookings
                    }
                else:
                    return {
                        'success': False,
                        'error': 'Payment not found or already processed'
                    }
            else:
                return {
                    'success': False,
                    'error': f'Payment not successful. Status: {intent.status}'
                }
                
        except stripe.error.StripeError as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'stripe_error'
            }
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
        """Process Stripe webhook for real-time updates"""
        try:
            # Verify webhook signature
            event = stripe.Webhook.construct_event(
                payload, sig_header, STRIPE_WEBHOOK_SECRET
            )
            
            # Handle different event types
            if event['type'] == 'payment_intent.succeeded':
                return PaymentService._handle_payment_success(event)
            elif event['type'] == 'payment_intent.payment_failed':
                return PaymentService._handle_payment_failure(event)
            elif event['type'] == 'payment_intent.canceled':
                return PaymentService._handle_payment_cancellation(event)
            else:
                return {
                    'success': True,
                    'message': f'Unhandled event type: {event["type"]}'
                }
                
        except ValueError as e:
            return {
                'success': False,
                'error': 'Invalid payload'
            }
        except stripe.error.SignatureVerificationError as e:
            return {
                'success': False,
                'error': 'Invalid signature'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def _handle_payment_success(event):
        """Handle successful payment webhook"""
        payment_intent = event['data']['object']
        payment_intent_id = payment_intent['id']
        
        # Confirm the payment (this will also send emails)
        result = PaymentService.confirm_payment(payment_intent_id)
        return result
    
    @staticmethod
    def _handle_payment_failure(event):
        """Handle failed payment webhook"""
        payment_intent = event['data']['object']
        payment_intent_id = payment_intent['id']
        
        try:
            payment = Payment.objects.filter(
                external_payment_id=payment_intent_id
            ).first()
            
            if payment:
                payment.mark_failed("Payment failed")
                
                # Cancel related bookings
                bookings = payment.bookings.all()
                for booking in bookings:
                    booking.cancel_booking()
                
                # Send payment failed notification email
                try:
                    from .email_service import EmailService
                    EmailService.send_payment_failed_notification(payment)
                except Exception as email_error:
                    # Log email error but don't fail the webhook processing
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Failed to send failure notification email: {str(email_error)}")
                
                return {
                    'success': True,
                    'payment': payment,
                    'bookings': bookings
                }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def _handle_payment_cancellation(event):
        """Handle payment cancellation webhook"""
        payment_intent = event['data']['object']
        payment_intent_id = payment_intent['id']
        
        try:
            payment = Payment.objects.filter(
                external_payment_id=payment_intent_id
            ).first()
            
            if payment:
                payment.mark_cancelled()
                
                # Cancel related bookings
                bookings = payment.bookings.all()
                for booking in bookings:
                    booking.cancel_booking()
                
                # Send payment cancelled notification email
                try:
                    from .email_service import EmailService
                    EmailService.send_payment_failed_notification(payment)  # Reuse the failed template for cancelled
                except Exception as email_error:
                    # Log email error but don't fail the webhook processing
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Failed to send cancellation notification email: {str(email_error)}")
                
                return {
                    'success': True,
                    'payment': payment,
                    'bookings': bookings
                }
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
                    
                    # Send booking confirmation email
                    EmailService.send_booking_confirmation(booking)
                    
                else:
                    # Multiple bookings - send multiple slots confirmation email
                    EmailService.send_multiple_slots_confirmation(payment)
                    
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
                
                # Send multiple slots confirmation email (this includes payment receipt)
                EmailService.send_multiple_slots_confirmation(payment)
                    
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
        """Create a payment intent for multiple slots"""
        try:
            # Calculate final amount after discount
            final_amount = total_amount - promo_discount
            
            # Create payment record
            payment = Payment.objects.create(
                provider='stripe',
                amount=final_amount,
                currency='INR',
                status=Payment.STATUS_PENDING,
                reference=f"STRIPE_{uuid.uuid4().hex[:16]}",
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
            
            # Create Stripe payment intent
            intent = stripe.PaymentIntent.create(
                amount=int(final_amount * 100),  # Convert to cents
                currency='inr',
                metadata={
                    'payment_id': payment.id,
                    'user_id': user.id,
                    'slots_count': len(bookings)
                }
            )
            
            # Update payment with Stripe ID
            payment.external_payment_id = intent.id
            payment.save()
            
            return {
                'success': True,
                'payment': payment,
                'bookings': bookings,
                'client_secret': intent.client_secret,
                'turf': bookings[0].slot.turf if bookings else None,
                'unit': bookings[0].slot.unit if bookings else None
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'stripe_error'
            }
    
    @staticmethod
    def get_payment_status(payment_id):
        """Get real-time payment status from Stripe"""
        try:
            payment = Payment.objects.get(id=payment_id)
            
            if payment.provider == 'stripe' and payment.external_payment_id:
                # Retrieve from Stripe
                intent = stripe.PaymentIntent.retrieve(payment.external_payment_id)
                
                # Update local status if different
                if intent.status == 'succeeded' and payment.status != Payment.STATUS_SUCCESS:
                    payment.mark_success(payment.external_payment_id)
                    
                    # Update related bookings
                    bookings = payment.bookings.all()
                    for booking in bookings:
                        booking.mark_paid(payment)
                    
                    # Send confirmation emails
                    try:
                        from .email_service import EmailService
                        # Send multiple slots confirmation email (this includes payment receipt)
                        EmailService.send_multiple_slots_confirmation(payment)
                    except Exception as email_error:
                        import logging
                        logger = logging.getLogger(__name__)
                        logger.error(f"Failed to send confirmation emails: {str(email_error)}")
                
                elif intent.status == 'canceled' and payment.status != Payment.STATUS_CANCELLED:
                    payment.mark_cancelled()
                    
                    # Cancel related bookings
                    bookings = payment.bookings.all()
                    for booking in bookings:
                        booking.cancel_booking()
                    
                    # Send cancellation notification email
                    try:
                        from .email_service import EmailService
                        EmailService.send_payment_failed_notification(payment)
                    except Exception as email_error:
                        import logging
                        logger = logging.getLogger(__name__)
                        logger.error(f"Failed to send cancellation notification email: {str(email_error)}")
                
                return {
                    'success': True,
                    'payment': payment,
                    'stripe_status': intent.status,
                    'local_status': payment.status
                }
            else:
                return {
                    'success': True,
                    'payment': payment,
                    'stripe_status': None,
                    'local_status': payment.status
                }
                
        except Payment.DoesNotExist:
            return {
                'success': False,
                'error': 'Payment not found'
            }
        except stripe.error.StripeError as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'stripe_error'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
