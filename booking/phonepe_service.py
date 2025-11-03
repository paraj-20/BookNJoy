# booking/phonepe_service.py
import requests
import json
import uuid
import hmac
import hashlib
import base64
import logging
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from django.http import JsonResponse
from .models import Payment, Booking, Slot, PendingPayment
from datetime import timedelta
from .payment_config import get_phonepe_keys, is_phonepe_configured

# Set up logging
logger = logging.getLogger(__name__)

# Configure PhonePe
phonepe_keys = get_phonepe_keys()
phonepe_configured = is_phonepe_configured()

class PhonePeService:
    """Service class for handling PhonePe payment operations"""
    
    @staticmethod
    def generate_checksum(payload, salt_key, salt_index):
        """Generate PhonePe checksum"""
        try:
            # Convert payload to string if it's a dict
            if isinstance(payload, dict):
                payload_str = json.dumps(payload, separators=(',', ':'))
            else:
                payload_str = str(payload)
            
            # Create the string to hash - PhonePe API v2 format
            string_to_hash = base64.b64encode(payload_str.encode('utf-8')).decode('utf-8') + '/pg/v1/pay' + salt_key
            
            # Generate SHA256 hash
            hash_string = hashlib.sha256(string_to_hash.encode('utf-8')).hexdigest()
            
            # Create final checksum
            checksum = hash_string + '###' + salt_index
            
            return checksum
        except Exception as e:
            logger.error(f"Error generating checksum: {e}")
            return None
    
    @staticmethod
    def verify_checksum(payload, checksum, salt_key, salt_index):
        """Verify PhonePe checksum"""
        try:
            expected_checksum = PhonePeService.generate_checksum(payload, salt_key, salt_index)
            return expected_checksum == checksum
        except Exception as e:
            logger.error(f"Error verifying checksum: {e}")
            return False
    
    @staticmethod
    def create_payment_request(booking, user):
        """Create a mock PhonePe payment request for testing"""
        try:
            # Create payment record
            payment = Payment.objects.create(
                provider='phonepe',
                amount=booking.price,
                currency='INR',
                status=Payment.STATUS_PENDING,
                reference=f"PP_{uuid.uuid4().hex[:16]}",
                user=user
            )
            
            # Set expiry time (7 minutes)
            payment.set_expiry(minutes=7)
            
            # For demo/testing mode, create a mock payment URL
            if getattr(settings, 'PHONEPE_DEMO_MODE', True):
                # Create a mock PhonePe payment page URL
                mock_payment_url = f"{settings.BASE_URL}/payment/phonepe/mock/?payment_id={payment.id}"
                
                # Update payment with mock transaction ID
                payment.external_payment_id = payment.reference
                payment.meta = {
                    'phonepe_transaction_id': payment.reference,
                    'phonepe_response': {'success': True, 'mock': True},
                    'payment_url': mock_payment_url,
                    'mock_payment': True
                }
                payment.save()
                
                # Associate the payment with the booking
                booking.payment = payment
                booking.save(update_fields=['payment'])
                
                return {
                    'success': True,
                    'payment': payment,
                    'payment_url': mock_payment_url,
                    'transaction_id': payment.reference,
                    'mock_payment': True
                }
            else:
                # Real PhonePe API integration (when not in demo mode)
                return PhonePeService._create_real_payment_request(booking, user, payment)
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def _create_real_payment_request(booking, user, payment):
        """Create a real PhonePe payment request (for production)"""
        try:
            # Prepare payment request payload
            amount_in_paise = int(booking.price * 100)
            
            payload = {
                "merchantId": phonepe_keys['merchant_id'],
                "merchantTransactionId": payment.reference,
                "merchantUserId": phonepe_keys['merchant_user_id'],
                "amount": amount_in_paise,
                "redirectUrl": f"{settings.BASE_URL}/payment/phonepe/callback/",
                "redirectMode": "POST",
                "callbackUrl": f"{settings.BASE_URL}/payment/phonepe/webhook/",
                "mobileNumber": user.profile.phone if hasattr(user, 'profile') and user.profile.phone else "",
                "paymentInstrument": {
                    "type": "PAY_PAGE"
                }
            }
            
            # Generate checksum
            checksum = PhonePeService.generate_checksum(payload, phonepe_keys['salt_key'], phonepe_keys['salt_index'])
            
            if not checksum:
                return {
                    'success': False,
                    'error': 'Failed to generate checksum',
                    'error_type': 'checksum_error'
                }
            
            # Prepare request headers
            headers = {
                'Content-Type': 'application/json',
                'X-VERIFY': f"{checksum}###{phonepe_keys['salt_index']}",
                'accept': 'application/json'
            }
            
            # Make API request to PhonePe API v2
            response = requests.post(
                f"{phonepe_keys['base_url']}/pg/v1/pay",
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                response_data = response.json()
                
                if response_data.get('success'):
                    # Update payment with PhonePe transaction ID
                    payment.external_payment_id = response_data['data']['merchantTransactionId']
                    payment.meta = {
                        'phonepe_transaction_id': response_data['data']['merchantTransactionId'],
                        'phonepe_response': response_data,
                        'payment_url': response_data['data']['instrumentResponse']['redirectInfo']['url']
                    }
                    payment.save()
                    
                    # Associate the payment with the booking
                    booking.payment = payment
                    booking.save(update_fields=['payment'])
                    
                    return {
                        'success': True,
                        'payment': payment,
                        'payment_url': response_data['data']['instrumentResponse']['redirectInfo']['url'],
                        'transaction_id': response_data['data']['merchantTransactionId']
                    }
                else:
                    return {
                        'success': False,
                        'error': response_data.get('message', 'Payment request failed'),
                        'error_type': 'phonepe_error'
                    }
            else:
                return {
                    'success': False,
                    'error': f'HTTP {response.status_code}: {response.text}',
                    'error_type': 'http_error'
                }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Network error: {str(e)}',
                'error_type': 'network_error'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def create_payment_request_for_multiple(bookings, user, payment):
        """Create a PhonePe payment request for multiple bookings"""
        try:
            # For demo/testing mode, create a mock payment URL
            if getattr(settings, 'PHONEPE_DEMO_MODE', True):
                # Create a mock PhonePe payment page URL
                mock_payment_url = f"{settings.BASE_URL}/payment/phonepe/mock/?payment_id={payment.id}"
                
                # Update payment with mock transaction ID
                payment.external_payment_id = payment.reference
                payment.meta = {
                    'phonepe_transaction_id': payment.reference,
                    'phonepe_response': {'success': True, 'mock': True},
                    'payment_url': mock_payment_url,
                    'mock_payment': True
                }
                payment.save()
                
                # Associate the payment with the bookings
                for booking in bookings:
                    booking.payment = payment
                    booking.save(update_fields=['payment'])
                
                return {
                    'success': True,
                    'payment': payment,
                    'payment_url': mock_payment_url,
                    'transaction_id': payment.reference,
                    'mock_payment': True
                }
            else:
                # Real PhonePe API integration (when not in demo mode)
                return PhonePeService._create_real_payment_request_for_multiple(bookings, user, payment)
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def _create_real_payment_request_for_multiple(bookings, user, payment):
        """Create a real PhonePe payment request for multiple bookings (for production)"""
        try:
            # Calculate total amount
            total_amount = sum(booking.price for booking in bookings)
            amount_in_paise = int(total_amount * 100)
            
            # Prepare payment request payload
            payload = {
                "merchantId": phonepe_keys['merchant_id'],
                "merchantTransactionId": payment.reference,
                "merchantUserId": phonepe_keys['merchant_user_id'],
                "amount": amount_in_paise,
                "redirectUrl": f"{settings.BASE_URL}/payment/phonepe/callback/",
                "redirectMode": "POST",
                "callbackUrl": f"{settings.BASE_URL}/payment/phonepe/webhook/",
                "mobileNumber": user.profile.phone if hasattr(user, 'profile') and user.profile.phone else "",
                "paymentInstrument": {
                    "type": "PAY_PAGE"
                }
            }
            
            # Generate checksum
            checksum = PhonePeService.generate_checksum(payload, phonepe_keys['salt_key'], phonepe_keys['salt_index'])
            
            if not checksum:
                return {
                    'success': False,
                    'error': 'Failed to generate checksum',
                    'error_type': 'checksum_error'
                }
            
            # Prepare request headers
            headers = {
                'Content-Type': 'application/json',
                'X-VERIFY': f"{checksum}###{phonepe_keys['salt_index']}",
                'accept': 'application/json'
            }
            
            # Make API request
            response = requests.post(
                f"{phonepe_keys['base_url']}/pg/v1/pay",
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                response_data = response.json()
                
                if response_data.get('success'):
                    return {
                        'success': True,
                        'payment_url': response_data['data']['instrumentResponse']['redirectInfo']['url'],
                        'transaction_id': response_data['data']['merchantTransactionId'],
                        'meta': {
                            'phonepe_transaction_id': response_data['data']['merchantTransactionId'],
                            'phonepe_response': response_data,
                            'payment_url': response_data['data']['instrumentResponse']['redirectInfo']['url']
                        }
                    }
                else:
                    return {
                        'success': False,
                        'error': response_data.get('message', 'Payment request failed'),
                        'error_type': 'phonepe_error'
                    }
            else:
                return {
                    'success': False,
                    'error': f'HTTP {response.status_code}: {response.text}',
                    'error_type': 'http_error'
                }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Network error: {str(e)}',
                'error_type': 'network_error'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def create_payment_request_for_slots(pending_payment, user, payment_amount=None, payment_type='full', promo_code=None, promo_discount_amount=0, original_amount=None):
        """Create a PhonePe payment request for multiple slots from pending payment"""
        try:
            # Get selected slots
            selected_slots = pending_payment.selected_slots
            if not selected_slots:
                return {
                    'success': False,
                    'error': 'No slots selected',
                    'error_type': 'validation_error'
                }
            
            # Calculate total amount
            total_amount = sum(slot.get('price', 0) for slot in selected_slots)
            
            # Use provided original_amount or calculate from slots
            if original_amount is None:
                original_amount = total_amount
            
            # Use provided payment amount or calculate based on payment type
            if payment_amount is not None:
                final_amount = payment_amount
            else:
                final_amount = total_amount
            
            # Calculate advance payment details if needed
            advance_percentage = None
            advance_amount = None
            venue_amount = None
            
            if payment_type == 'advance':
                try:
                    turf = pending_payment.turf
                    advance_percentage = turf.effective_advance_payment_percentage
                    # Calculate advance amount from original amount (before discount)
                    advance_amount = (original_amount * advance_percentage) / 100
                    venue_amount = original_amount - advance_amount
                    logger.debug(f"Advance payment - {advance_percentage}% of Rs.{original_amount} = Rs.{advance_amount}, Venue: Rs.{venue_amount}")
                except Exception as e:
                    logger.error(f"Error calculating advance payment: {e}")
                    advance_percentage = 30.0  # Default fallback
                    advance_amount = (original_amount * advance_percentage) / 100
                    venue_amount = original_amount - advance_amount
            
            # Create payment record
            payment = Payment.objects.create(
                provider='phonepe',
                amount=final_amount,
                currency='INR',
                status=Payment.STATUS_PENDING,
                reference=f"PP_{uuid.uuid4().hex[:16]}",
                user=user,
                original_amount=original_amount,
                payment_type=payment_type,
                advance_percentage=advance_percentage,
                advance_amount=advance_amount,
                venue_amount=venue_amount,
                promo_code=promo_code,
                promo_discount_amount=promo_discount_amount,
                meta={
                    'selected_slots': selected_slots,
                    'payment_type': payment_type,
                    'advance_percentage': advance_percentage,
                    'advance_amount': advance_amount,
                    'venue_amount': venue_amount,
                    'promo_code': promo_code,
                    'promo_discount_amount': promo_discount_amount
                }
            )
            
            # Set expiry time (7 minutes)
            payment.set_expiry(minutes=7)
            
            # For demo/testing mode, redirect to realistic mock payment page
            if getattr(settings, 'PHONEPE_DEMO_MODE', True):
                # Create a mock PhonePe payment page URL for realistic flow
                mock_payment_url = f"{settings.BASE_URL}/payment/phonepe/realistic/?payment_id={payment.id}"
                
                # Update payment with mock transaction ID
                payment.external_payment_id = payment.reference
                payment.meta = {
                    'mock_payment': True,
                    'selected_slots': selected_slots,
                    'payment_url': mock_payment_url,
                    'transaction_id': payment.reference
                }
                payment.save()
                
                return {
                    'success': True,
                    'payment': payment,
                    'payment_url': mock_payment_url,
                    'transaction_id': payment.reference,
                    'message': 'PhonePe payment page created',
                    'mock_payment': True,
                    'selected_slots': selected_slots,
                    'payment_reference': payment.reference
                }
            else:
                # Real PhonePe API integration (when not in demo mode)
                return PhonePeService._create_real_payment_request_for_slots(pending_payment, user, payment, final_amount, payment_type, promo_code, promo_discount_amount)
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def _create_real_payment_request_for_slots(pending_payment, user, payment, final_amount, payment_type, promo_code, promo_discount_amount):
        """Create a real PhonePe payment request for slots (for production)"""
        try:
            # Prepare payment request payload
            amount_in_paise = int(final_amount * 100)
            
            payload = {
                "merchantId": phonepe_keys['merchant_id'],
                "merchantTransactionId": payment.reference,
                "merchantUserId": phonepe_keys['merchant_user_id'],
                "amount": amount_in_paise,
                "redirectUrl": f"{settings.BASE_URL}/payment/phonepe/callback/",
                "redirectMode": "POST",
                "callbackUrl": f"{settings.BASE_URL}/payment/phonepe/webhook/",
                "mobileNumber": user.profile.phone if hasattr(user, 'profile') and user.profile.phone else "",
                "paymentInstrument": {
                    "type": "PAY_PAGE"
                }
            }
            
            # Generate checksum
            checksum = PhonePeService.generate_checksum(payload, phonepe_keys['salt_key'], phonepe_keys['salt_index'])
            
            if not checksum:
                return {
                    'success': False,
                    'error': 'Failed to generate checksum',
                    'error_type': 'checksum_error'
                }
            
            # Prepare request headers
            headers = {
                'Content-Type': 'application/json',
                'X-VERIFY': f"{checksum}###{phonepe_keys['salt_index']}",
                'accept': 'application/json'
            }
            
            # Make API request
            response = requests.post(
                f"{phonepe_keys['base_url']}/pg/v1/pay",
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                response_data = response.json()
                
                if response_data.get('success'):
                    # Store transaction ID in payment
                    payment.external_payment_id = response_data['data']['merchantTransactionId']
                    payment.meta = {
                        'phonepe_transaction_id': response_data['data']['merchantTransactionId'],
                        'phonepe_response': response_data,
                        'payment_url': response_data['data']['instrumentResponse']['redirectInfo']['url'],
                        'pending_payment_id': str(pending_payment.id)
                    }
                    payment.save()
                    
                    return {
                        'success': True,
                        'payment': payment,
                        'payment_url': response_data['data']['instrumentResponse']['redirectInfo']['url'],
                        'transaction_id': response_data['data']['merchantTransactionId']
                    }
                else:
                    return {
                        'success': False,
                        'error': response_data.get('message', 'Payment request failed'),
                        'error_type': 'phonepe_error'
                    }
            else:
                return {
                    'success': False,
                    'error': f'HTTP {response.status_code}: {response.text}',
                    'error_type': 'http_error'
                }
                
        except requests.exceptions.RequestException as e:
            logger.error(f"PhonePe RequestException: {str(e)}")
            return {
                'success': False,
                'error': f'Network error: {str(e)}',
                'error_type': 'network_error'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def verify_payment(transaction_id):
        """Verify PhonePe payment status"""
        try:
            # Prepare verification payload
            payload = {
                "merchantId": phonepe_keys['merchant_id'],
                "merchantTransactionId": transaction_id,
                "merchantUserId": phonepe_keys['merchant_user_id']
            }
            
            # Generate checksum
            checksum = PhonePeService.generate_checksum(payload, phonepe_keys['salt_key'], phonepe_keys['salt_index'])
            
            if not checksum:
                return {
                    'success': False,
                    'error': 'Failed to generate checksum',
                    'error_type': 'checksum_error'
                }
            
            # Prepare request headers
            headers = {
                'Content-Type': 'application/json',
                'X-VERIFY': f"{checksum}###{phonepe_keys['salt_index']}",
                'X-MERCHANT-ID': phonepe_keys['merchant_id'],
                'accept': 'application/json'
            }
            
            # Make API request
            response = requests.get(
                f"{phonepe_keys['base_url']}/pg/v1/status/{phonepe_keys['merchant_id']}/{transaction_id}",
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                response_data = response.json()
                
                if response_data.get('success'):
                    return {
                        'success': True,
                        'status': response_data['data']['state'],
                        'response': response_data
                    }
                else:
                    return {
                        'success': False,
                        'error': response_data.get('message', 'Payment verification failed'),
                        'error_type': 'phonepe_error'
                    }
            else:
                return {
                    'success': False,
                    'error': f'HTTP {response.status_code}: {response.text}',
                    'error_type': 'http_error'
                }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Network error: {str(e)}',
                'error_type': 'network_error'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def _confirm_mock_payment(payment):
        """Confirm a mock payment and create bookings"""
        try:
            # Mark payment as successful
            payment.mark_success(payment.external_payment_id)
            
            # Update payment meta with selected slots data
            payment.meta.update({
                'mock_payment_confirmed': True,
                'confirmed_at': timezone.now().isoformat(),
                'selected_slots': payment.meta.get('selected_slots', [])
            })
            payment.save()
            
            logger.info(f"Mock payment {payment.id} marked as {payment.status}")
            
            # Create bookings from pending payment or existing bookings
            bookings = []
            
            # Debug: Log payment meta
            logger.info(f"DEBUG: Payment {payment.id} meta: {payment.meta}")
            
            # Check if we have selected slots in meta
            selected_slots = []
            if payment.meta and 'selected_slots' in payment.meta:
                selected_slots = payment.meta['selected_slots']
                logger.info(f"DEBUG: Found {len(selected_slots)} selected slots in payment meta")
            
            # Also try to get selected slots from pending payment if available
            if not selected_slots:
                logger.info(f"DEBUG: No selected slots in payment meta, trying to get from pending payment")
                try:
                    from .models import PendingPayment
                    # Try to find the pending payment associated with this payment
                    pending_payment = PendingPayment.objects.filter(
                        user=payment.user,
                        created_at__gte=payment.created_at - timedelta(minutes=10)
                    ).order_by('-created_at').first()
                    
                    if pending_payment and pending_payment.selected_slots:
                        selected_slots = pending_payment.selected_slots
                        # Store in payment meta for future reference
                        if payment.meta is None:
                            payment.meta = {}
                        payment.meta['selected_slots'] = selected_slots
                        payment.save(update_fields=['meta'])
                        logger.info(f"Retrieved {len(selected_slots)} slots from pending payment {pending_payment.id}")
                    else:
                        logger.warning(f"DEBUG: No pending payment found or pending payment has no selected_slots")
                except Exception as e:
                    logger.error(f"Error retrieving slots from pending payment: {e}")
            
            logger.info(f"DEBUG: Total selected_slots to process: {len(selected_slots)}")
            
            # Create bookings for each selected slot
            for slot_data in selected_slots:
                try:
                    from .models import Slot, Booking
                    
                    # Get the slot
                    slot = Slot.objects.get(id=slot_data['slot_id'])
                    
                    # Additional validation: Check if slot is still available
                    if slot.is_booked:
                        logger.warning(f"Slot {slot.id} is already booked, skipping")
                        continue
                    
                    # Create booking
                    booking = Booking.objects.create(
                        slot=slot,
                        user=payment.user,
                        price=slot_data.get('price', slot.price),
                        status=Booking.STATUS_PAID,
                        payment=payment
                    )
                    
                    # Mark slot as booked
                    slot.is_booked = True
                    slot.save()
                    
                    bookings.append(booking)
                    logger.info(f"Created booking {booking.id} for slot {slot.id} at {slot.turf.name}")
                    
                except Exception as e:
                    logger.error(f"Error creating booking for slot {slot_data}: {e}")
                    continue
            
            # If no bookings created from slots, try to get existing bookings
            if not bookings:
                existing_bookings = list(payment.bookings.all())
                if existing_bookings:
                    logger.info(f"DEBUG: Found {len(existing_bookings)} existing bookings for payment {payment.id}")
                    bookings = existing_bookings
                else:
                    logger.warning(f"DEBUG: No bookings created and no existing bookings found for payment {payment.id}")
            
            # Send confirmation emails
            if bookings:
                try:
                    from .email_service import EmailService
                    EmailService.send_booking_confirmation(bookings[0], payment)
                    logger.info(f"Sent confirmation email for payment {payment.id}")
                except Exception as e:
                    logger.error(f"Error sending confirmation email: {e}")
            
            return {
                'success': True,
                'payment': payment,
                'bookings': bookings,
                'message': 'Mock payment confirmed successfully'
            }
            
        except Exception as e:
            logger.error(f"Error confirming mock payment: {e}")
            return {
                'success': False,
                'error': str(e),
                'error_type': 'general_error'
            }
    
    @staticmethod
    def confirm_payment(transaction_id):
        """Confirm a payment after successful completion"""
        try:
            # Find the payment record
            payment = Payment.objects.filter(
                external_payment_id=transaction_id
            ).first()
            
            if not payment:
                return {
                    'success': False,
                    'error': f'Payment not found for transaction_id: {transaction_id}'
                }
            
            # Check if this is a mock payment
            if payment.meta and payment.meta.get('mock_payment', False):
                # Handle mock payment confirmation
                return PhonePeService._confirm_mock_payment(payment)
            else:
                # Verify payment status with real PhonePe API
                verification_result = PhonePeService.verify_payment(transaction_id)
                
                if not verification_result['success']:
                    return verification_result
                
                payment_status = verification_result['status']
            
            if payment.status != Payment.STATUS_PENDING:
                return {
                    'success': False,
                    'error': f'Payment already processed with status: {payment.status}'
                }
            
            if payment_status == 'COMPLETED':
                # Mark payment as successful
                payment.mark_success(transaction_id)
                
                # Update payment meta with PhonePe details
                payment.meta.update({
                    'phonepe_transaction_id': transaction_id,
                    'payment_verified': True,
                    'verification_response': verification_result['response']
                })
                payment.save()
                
                logger.info(f"Payment {payment.id} marked as {payment.status}")
                
                # Update all related bookings
                bookings = payment.bookings.all()
                logger.debug(f"Found {bookings.count()} bookings for payment {payment.id}")
                
                # If no bookings found, try to create from pending payment
                if bookings.count() == 0:
                    if payment.meta and 'pending_payment_id' in payment.meta:
                        pending_payment_id = payment.meta['pending_payment_id']
                        logger.debug(f"No bookings found, trying to create from pending payment {pending_payment_id}")
                        try:
                            pending_payment = PendingPayment.objects.get(id=pending_payment_id)
                            
                            # Create bookings from pending payment
                            created_bookings = []
                            for slot_data in pending_payment.selected_slots:
                                try:
                                    slot = Slot.objects.get(id=slot_data['slot_id'])
                                    
                                    booking = Booking.objects.create(
                                        user=payment.user,
                                        slot=slot,
                                        payment=payment,
                                        status=Booking.STATUS_PENDING,
                                        price=slot_data.get('price', 0)
                                    )
                                    created_bookings.append(booking)
                                    logger.debug(f"Created booking {booking.id} for slot {slot.id}")
                                except Exception as e:
                                    logger.error(f"Error creating booking for slot {slot_data.get('slot_id')}: {e}")
                            
                            if created_bookings:
                                bookings = created_bookings
                                logger.info(f"Created {len(created_bookings)} bookings from pending payment")
                                
                                # Deactivate the pending payment
                                pending_payment.is_active = False
                                pending_payment.save()
                                logger.info(f"Deactivated pending payment {pending_payment.id}")
                                
                        except Exception as e:
                            logger.error(f"Error processing pending payment: {e}")
                
                for booking in bookings:
                    logger.debug(f"Marking booking {booking.id} as paid")
                    booking.mark_paid(payment)
                    logger.debug(f"Booking {booking.id} status is now {booking.status}")
                    
                    # Also mark the slot as booked
                    if hasattr(booking, 'slot') and booking.slot:
                        booking.slot.is_booked = True
                        booking.slot.save()
                        logger.debug(f"Marked slot {booking.slot.id} as booked")
                
                # Send payment receipt email
                try:
                    from .email_service import EmailService
                    EmailService.send_payment_receipt(payment)
                except Exception as email_error:
                    logger.error(f"Failed to send payment receipt email: {str(email_error)}")
                
                return {
                    'success': True,
                    'payment': payment,
                    'bookings': bookings
                }
            else:
                return {
                    'success': False,
                    'error': f'Payment not successful. Status: {payment_status}'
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
    def process_webhook(payload, signature):
        """Process PhonePe webhook for real-time updates"""
        try:
            # Parse webhook payload
            webhook_data = json.loads(payload)
            
            # Verify webhook signature if available
            if signature:
                # PhonePe webhook signature verification logic here
                # For now, we'll process the webhook
                pass
            
            # Handle different event types
            event_type = webhook_data.get('event')
            
            if event_type == 'PAYMENT_SUCCESS':
                return PhonePeService._handle_payment_success(webhook_data)
            elif event_type == 'PAYMENT_FAILED':
                return PhonePeService._handle_payment_failure(webhook_data)
            else:
                return {
                    'success': True,
                    'message': f'Unhandled event type: {event_type}'
                }
                
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': 'Invalid JSON payload'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def _handle_payment_success(webhook_data):
        """Handle successful payment webhook"""
        transaction_id = webhook_data.get('data', {}).get('merchantTransactionId')
        
        if transaction_id:
            # Confirm the payment
            result = PhonePeService.confirm_payment(transaction_id)
            return result
        
        return {
            'success': False,
            'error': 'No transaction ID found in webhook data'
        }
    
    @staticmethod
    def _handle_payment_failure(webhook_data):
        """Handle failed payment webhook"""
        transaction_id = webhook_data.get('data', {}).get('merchantTransactionId')
        
        try:
            payment = Payment.objects.filter(
                external_payment_id=transaction_id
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
    def get_payment_status(payment_id):
        """Get real-time payment status from PhonePe"""
        try:
            payment = Payment.objects.get(id=payment_id)
            
            if payment.provider == 'phonepe' and payment.external_payment_id:
                # Verify payment status
                verification_result = PhonePeService.verify_payment(payment.external_payment_id)
                
                if verification_result['success']:
                    payment_status = verification_result['status']
                    
                    # Update local status if different
                    if payment_status == 'COMPLETED' and payment.status != Payment.STATUS_SUCCESS:
                        payment.mark_success(payment.external_payment_id)
                        
                        # Update related bookings
                        bookings = payment.bookings.all()
                        for booking in bookings:
                            booking.mark_paid(payment)
                        
                        # Send payment receipt email
                        try:
                            from .email_service import EmailService
                            EmailService.send_payment_receipt(payment)
                        except Exception as email_error:
                            logger.error(f"Failed to send payment receipt email: {str(email_error)}")
                    
                    return {
                        'success': True,
                        'payment': payment,
                        'phonepe_status': payment_status,
                        'local_status': payment.status
                    }
                else:
                    return verification_result
            else:
                return {
                    'success': True,
                    'payment': payment,
                    'phonepe_status': None,
                    'local_status': payment.status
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
