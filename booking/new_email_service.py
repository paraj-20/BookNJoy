# booking/new_email_service.py
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from django.core.files.base import ContentFile
from .models import Payment, Booking, OfflineBooking
from .pdf_service import PDFService
import logging
import io

logger = logging.getLogger(__name__)

class NewEmailService:
    """
    New Email Service with PDF attachment functionality
    """
    
    @staticmethod
    def _ensure_smtp_backend():
        """Ensure SMTP backend is used for actual email sending"""
        if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
            print("DEBUG: Switching from console to SMTP backend for actual email sending")
            settings.EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
            return True
        return False
    
    @staticmethod
    def send_booking_confirmation_with_pdf(booking, payment=None, is_offline=False):
        """Send booking confirmation email with PDF attachment"""
        try:
            # Determine recipient email
            if is_offline and hasattr(booking, 'customer_email'):
                recipient_email = booking.customer_email
                recipient_name = booking.customer_name
            else:
                recipient_email = booking.user.email
                recipient_name = booking.user.first_name or booking.user.username
            
            if not recipient_email:
                logger.warning(f"No email found for booking {booking.id}")
                return False
            
            # Prepare email context
            slot = booking.get_primary_slot() if hasattr(booking, 'get_primary_slot') else booking.slot
            
            # For multiple slots, get all related bookings
            bookings = None
            total_amount = booking.price
            total_duration = slot.duration if slot else 0
            
            if payment and hasattr(payment, 'bookings'):
                bookings = payment.bookings.all()
                if bookings.count() > 1:
                    total_amount = sum(float(b.price) for b in bookings)
                    total_duration = sum(float(b.slot.duration) for b in bookings)
            
            # Generate PDF attachment using the same service as web download
            pdf_bytes = None
            try:
                print(f"DEBUG: Generating PDF attachment for booking {booking.id}")
                print(f"DEBUG: Booking details - ID: {booking.id}, Price: {booking.price}")
                print(f"DEBUG: Payment details - ID: {payment.id if payment else 'None'}, Amount: {payment.amount if payment else 'None'}")
                print(f"DEBUG: Related bookings count: {bookings.count() if bookings else 'None'}")
                print(f"DEBUG: Total amount: {total_amount}")
                
                pdf_bytes = PDFService.generate_corporate_receipt_pdf(
                    booking=booking,
                    payment=payment,
                    related_bookings=bookings,
                    total_amount=total_amount,
                    is_offline=is_offline
                )
                
                if pdf_bytes:
                    logger.info(f"PDF attachment generated successfully for booking {booking.id}")
                    print(f"DEBUG: PDF attachment generated: {len(pdf_bytes)} bytes")
                    print(f"DEBUG: PDF bytes type: {type(pdf_bytes)}")
                else:
                    logger.warning(f"PDF attachment generation returned None for booking {booking.id}")
                    print(f"DEBUG: PDF attachment generation returned None")
                    
            except Exception as pdf_error:
                logger.error(f"PDF attachment generation failed: {str(pdf_error)}")
                print(f"DEBUG: PDF attachment generation error: {str(pdf_error)}")
                import traceback
                traceback.print_exc()
                
                # Try fallback PDF generation
                try:
                    print(f"DEBUG: Trying fallback PDF generation...")
                    pdf_bytes = NewEmailService._generate_simple_pdf(booking, payment, is_offline)
                    if pdf_bytes:
                        print(f"DEBUG: Fallback PDF generated: {len(pdf_bytes)} bytes")
                    else:
                        print(f"DEBUG: Fallback PDF generation also failed")
                except Exception as fallback_error:
                    print(f"DEBUG: Fallback PDF generation failed: {str(fallback_error)}")
                    pdf_bytes = None
            
            # Create context for email template
            context = {
                'user': booking.user if not is_offline else None,
                'booking': booking,
                'bookings': bookings,
                'payment': payment,
                'slot': slot,
                'is_offline': is_offline,
                'recipient_name': recipient_name,
                'total_amount': total_amount,
                'total_duration': total_duration,
            }
            
            # Render email templates
            subject = f"Booking Confirmed - {f'BNJ-{booking.id:06d}'}"
            html_message = render_to_string('booking/emails/new_booking_confirmation.html', context)
            plain_message = render_to_string('booking/emails/new_booking_confirmation.txt', context)
            
            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[recipient_email],
            )
            
            # Attach HTML version
            email.attach_alternative(html_message, "text/html")
            
            # Attach PDF if generated successfully
            if pdf_bytes:
                pdf_filename = f"BookNJoy_Booking_Receipt_{f'BNJ-{booking.id:06d}'}.pdf"
                email.attach(pdf_filename, pdf_bytes, 'application/pdf')
                logger.info(f"PDF attachment added: {pdf_filename}")
                print(f"DEBUG: PDF attachment added: {pdf_filename} ({len(pdf_bytes)} bytes)")
            else:
                logger.warning(f"No PDF attachment for booking {booking.id}")
                print(f"DEBUG: No PDF attachment for booking {booking.id}")
            
            # Ensure SMTP backend for actual email sending
            backend_switched = NewEmailService._ensure_smtp_backend()
            
            # Send email
            print(f"DEBUG: Sending email to {recipient_email}")
            print(f"DEBUG: Email subject: {subject}")
            print(f"DEBUG: Email attachments count: {len(email.attachments)}")
            for i, attachment in enumerate(email.attachments):
                print(f"DEBUG: Attachment {i}: {attachment[0]} ({len(attachment[1])} bytes)")
            
            result = email.send()
            print(f"DEBUG: Email send result: {result}")
            
            # Additional check - verify email was created properly
            if hasattr(email, 'attachments') and email.attachments:
                print(f"DEBUG: Email has {len(email.attachments)} attachments before sending")
                if pdf_bytes:
                    print(f"DEBUG: PDF attachment verified: {len(pdf_bytes)} bytes")
            else:
                print("DEBUG: WARNING - Email has no attachments before sending!")
            
            # Restore console backend if it was switched
            if backend_switched:
                settings.EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
                print("DEBUG: Restored console backend")
            
            if result:
                logger.info(f"Booking confirmation email sent successfully to {recipient_email}")
                print(f"DEBUG: Booking confirmation email sent to {recipient_email}")
                return True
            else:
                logger.error(f"Failed to send booking confirmation email to {recipient_email}")
                print(f"DEBUG: Failed to send booking confirmation email to {recipient_email}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending booking confirmation email: {str(e)}")
            print(f"DEBUG: Error sending booking confirmation email: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def _generate_simple_pdf(booking, payment=None, is_offline=False):
        """Simple PDF generation fallback using ReportLab"""
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.lib import colors
            from io import BytesIO
            
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
            
            # Container for the 'Flowable' objects
            elements = []
            
            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=1,  # Center alignment
                textColor=colors.HexColor('#1e40af')
            )
            
            # Title
            title = Paragraph("BookNJoy - Booking Receipt", title_style)
            elements.append(title)
            elements.append(Spacer(1, 20))
            
            # Booking details
            slot = booking.get_primary_slot() if hasattr(booking, 'get_primary_slot') else booking.slot
            
            booking_data = [
                ['Booking Reference:', f'BNJ-{booking.id:06d}'],
                ['Date:', booking.created_at.strftime('%B %d, %Y')],
                ['Turf Name:', slot.turf.name],
                ['Court/Unit:', slot.unit.name if hasattr(slot, 'unit') else 'Main Court'],
                ['Time:', f"{slot.start_time.strftime('%I:%M %p')} - {slot.end_time.strftime('%I:%M %p')}"],
                ['Duration:', f"{slot.duration} hours"],
                ['Amount:', f"₹{booking.price}"],
            ]
            
            if is_offline:
                booking_data.extend([
                    ['Customer Name:', booking.customer_name],
                    ['Customer Email:', booking.customer_email],
                    ['Payment Status:', 'Pay at Venue'],
                ])
            else:
                booking_data.extend([
                    ['Customer Name:', booking.user.first_name or booking.user.username],
                    ['Customer Email:', booking.user.email],
                    ['Payment Status:', 'Paid Online'],
                ])
            
            # Create table
            table = Table(booking_data, colWidths=[2*inch, 3*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 30))
            
            # Footer
            footer = Paragraph("Thank you for choosing BookNJoy!", styles['Normal'])
            elements.append(footer)
            
            # Build PDF
            doc.build(elements)
            buffer.seek(0)
            return buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Simple PDF generation failed: {str(e)}")
            return None
    
    @staticmethod
    def send_owner_notification_with_pdf(booking, payment=None, is_offline=False):
        """Send booking notification email to turf owner with PDF attachment"""
        try:
            # Get turf owner email
            turf_owner = booking.slot.turf.owner if not is_offline else booking.turf.owner
            owner_email = turf_owner.email
            
            if not owner_email:
                logger.warning(f"No email found for turf owner {turf_owner.username}")
                return False
            
            # Prepare email context for owner
            context = {
                'user': booking.user if not is_offline else None,
                'booking': booking,
                'payment': payment,
                'slot': booking.get_primary_slot() if hasattr(booking, 'get_primary_slot') else booking.slot,
                'turf': booking.slot.turf if not is_offline else booking.turf,
                'is_offline': is_offline,
                'is_owner_notification': True,
                'owner_name': turf_owner.first_name or turf_owner.username,
            }
            
            # Generate PDF receipt using the working PDF service with beautiful template
            pdf_bytes = None
            try:
                if is_offline:
                    pdf_bytes = PDFService.generate_offline_receipt_pdf_reportlab(booking)
                else:
                    from .pdf_service import PDFService
                    pdf_bytes = PDFService.generate_corporate_receipt_pdf(
                        booking=booking,
                        payment=payment,
                        related_bookings=[booking],
                        total_amount=booking.price,
                        is_offline=False
                    )
            except Exception as pdf_error:
                logger.error(f"Failed to generate PDF for owner: {str(pdf_error)}")
                pdf_bytes = None
            
            # Render email templates
            subject = f"New Booking Received - {f'BNJ-{booking.id:06d}'}"
            html_message = render_to_string('booking/emails/new_booking_confirmation.html', context)
            plain_message = render_to_string('booking/emails/new_booking_confirmation.txt', context)
            
            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[owner_email],
            )
            
            # Attach HTML version
            email.attach_alternative(html_message, "text/html")
            
            # Attach PDF if generated successfully
            if pdf_bytes:
                pdf_filename = f"BookNJoy_Receipt_{f'BNJ-{booking.id:06d}'}.pdf"
                email.attach(pdf_filename, pdf_bytes, 'application/pdf')
                logger.info(f"PDF attachment added for owner: {pdf_filename}")
            
            # Ensure SMTP backend for actual email sending
            backend_switched = NewEmailService._ensure_smtp_backend()
            
            # Send email
            result = email.send()
            
            # Restore console backend if it was switched
            if backend_switched:
                settings.EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
            
            if result:
                logger.info(f"Owner notification email sent successfully to {owner_email}")
                print(f"DEBUG: Owner notification email sent to {owner_email}")
                return True
            else:
                logger.error(f"Failed to send owner notification email to {owner_email}")
                print(f"DEBUG: Failed to send owner notification email to {owner_email}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending owner notification email: {str(e)}")
            print(f"DEBUG: Error sending owner notification email: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def _generate_simple_pdf(booking, payment=None, is_offline=False):
        """Simple PDF generation fallback using ReportLab"""
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.lib import colors
            from io import BytesIO
            
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
            
            # Container for the 'Flowable' objects
            elements = []
            
            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=1,  # Center alignment
                textColor=colors.HexColor('#1e40af')
            )
            
            # Title
            title = Paragraph("BookNJoy - Booking Receipt", title_style)
            elements.append(title)
            elements.append(Spacer(1, 20))
            
            # Booking details
            slot = booking.get_primary_slot() if hasattr(booking, 'get_primary_slot') else booking.slot
            
            booking_data = [
                ['Booking Reference:', f'BNJ-{booking.id:06d}'],
                ['Date:', booking.created_at.strftime('%B %d, %Y')],
                ['Turf Name:', slot.turf.name],
                ['Court/Unit:', slot.unit.name if hasattr(slot, 'unit') else 'Main Court'],
                ['Time:', f"{slot.start_time.strftime('%I:%M %p')} - {slot.end_time.strftime('%I:%M %p')}"],
                ['Duration:', f"{slot.duration} hours"],
                ['Amount:', f"₹{booking.price}"],
            ]
            
            if is_offline:
                booking_data.extend([
                    ['Customer Name:', booking.customer_name],
                    ['Customer Email:', booking.customer_email],
                    ['Payment Status:', 'Pay at Venue'],
                ])
            else:
                booking_data.extend([
                    ['Customer Name:', booking.user.first_name or booking.user.username],
                    ['Customer Email:', booking.user.email],
                    ['Payment Status:', 'Paid Online'],
                ])
            
            # Create table
            table = Table(booking_data, colWidths=[2*inch, 3*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 30))
            
            # Footer
            footer = Paragraph("Thank you for choosing BookNJoy!", styles['Normal'])
            elements.append(footer)
            
            # Build PDF
            doc.build(elements)
            buffer.seek(0)
            return buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Simple PDF generation failed: {str(e)}")
            return None
    
    @staticmethod
    def send_payment_receipt_with_pdf(payment):
        """Send payment receipt email with PDF attachment"""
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
            
            # Use the first booking for context
            primary_booking = bookings.first()
            
            # Prepare email context
            context = {
                'user': payment.user,
                'payment': payment,
                'booking': primary_booking,
                'bookings': bookings,
                'slot': primary_booking.slot,
                'total_amount': payment.amount,
                'payment_date': payment.updated_at,
                'receipt_number': payment.reference,
            }
            
            # Generate PDF receipt using the working PDF service with beautiful template
            pdf_bytes = None
            try:
                from .pdf_service import PDFService
                pdf_bytes = PDFService.generate_corporate_receipt_pdf(
                    booking=primary_booking,
                    payment=payment,
                    related_bookings=bookings,
                    total_amount=payment.amount,
                    is_offline=False
                )
            except Exception as pdf_error:
                logger.error(f"Failed to generate PDF for payment receipt: {str(pdf_error)}")
                pdf_bytes = None
            
            # Render email templates
            subject = f"Payment Receipt - {payment.reference}"
            html_message = render_to_string('booking/emails/new_booking_confirmation.html', context)
            plain_message = render_to_string('booking/emails/new_booking_confirmation.txt', context)
            
            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[payment.user.email],
            )
            
            # Attach HTML version
            email.attach_alternative(html_message, "text/html")
            
            # Attach PDF if generated successfully
            if pdf_bytes:
                pdf_filename = f"BookNJoy_Payment_Receipt_{payment.reference}.pdf"
                email.attach(pdf_filename, pdf_bytes, 'application/pdf')
                logger.info(f"PDF attachment added: {pdf_filename}")
            
            # Ensure SMTP backend for actual email sending
            backend_switched = NewEmailService._ensure_smtp_backend()
            
            # Send email
            result = email.send()
            
            # Restore console backend if it was switched
            if backend_switched:
                settings.EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
            
            if result:
                logger.info(f"Payment receipt email sent successfully to {payment.user.email}")
                print(f"DEBUG: Payment receipt email sent to {payment.user.email}")
                
                # Mark that receipt email has been sent
                if not payment.meta:
                    payment.meta = {}
                payment.meta['receipt_email_sent'] = True
                payment.save(update_fields=['meta'])
                return True
            else:
                logger.error(f"Failed to send payment receipt email to {payment.user.email}")
                print(f"DEBUG: Failed to send payment receipt email to {payment.user.email}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending payment receipt email: {str(e)}")
            print(f"DEBUG: Error sending payment receipt email: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def _generate_simple_pdf(booking, payment=None, is_offline=False):
        """Simple PDF generation fallback using ReportLab"""
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.lib import colors
            from io import BytesIO
            
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
            
            # Container for the 'Flowable' objects
            elements = []
            
            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=1,  # Center alignment
                textColor=colors.HexColor('#1e40af')
            )
            
            # Title
            title = Paragraph("BookNJoy - Booking Receipt", title_style)
            elements.append(title)
            elements.append(Spacer(1, 20))
            
            # Booking details
            slot = booking.get_primary_slot() if hasattr(booking, 'get_primary_slot') else booking.slot
            
            booking_data = [
                ['Booking Reference:', f'BNJ-{booking.id:06d}'],
                ['Date:', booking.created_at.strftime('%B %d, %Y')],
                ['Turf Name:', slot.turf.name],
                ['Court/Unit:', slot.unit.name if hasattr(slot, 'unit') else 'Main Court'],
                ['Time:', f"{slot.start_time.strftime('%I:%M %p')} - {slot.end_time.strftime('%I:%M %p')}"],
                ['Duration:', f"{slot.duration} hours"],
                ['Amount:', f"₹{booking.price}"],
            ]
            
            if is_offline:
                booking_data.extend([
                    ['Customer Name:', booking.customer_name],
                    ['Customer Email:', booking.customer_email],
                    ['Payment Status:', 'Pay at Venue'],
                ])
            else:
                booking_data.extend([
                    ['Customer Name:', booking.user.first_name or booking.user.username],
                    ['Customer Email:', booking.user.email],
                    ['Payment Status:', 'Paid Online'],
                ])
            
            # Create table
            table = Table(booking_data, colWidths=[2*inch, 3*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 30))
            
            # Footer
            footer = Paragraph("Thank you for choosing BookNJoy!", styles['Normal'])
            elements.append(footer)
            
            # Build PDF
            doc.build(elements)
            buffer.seek(0)
            return buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Simple PDF generation failed: {str(e)}")
            return None
