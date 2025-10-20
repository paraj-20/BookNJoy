# booking/pdf_service.py
import os
import tempfile
from django.template.loader import render_to_string
from django.conf import settings
from django.http import HttpResponse
from django.core.files.base import ContentFile
import logging
from io import BytesIO

logger = logging.getLogger(__name__)

class PDFService:
    """Service class for generating PDF receipts - Clean PDF 'abc' system only"""
    
    @staticmethod
    def generate_corporate_receipt_pdf(booking, payment=None, related_bookings=None, total_amount=None, is_offline=False):
        """Generate corporate receipt as PDF using clean, simple design - PDF 'abc' system"""
        try:
            # Try WeasyPrint first
            from weasyprint import HTML, CSS
            from weasyprint.text.fonts import FontConfiguration
            
            # Prepare context for PDF generation - same as web view
            if is_offline:
                primary_slot = booking.get_primary_slot()
                context = {
                    'booking': booking,
                    'payment': payment,
                    'turf': primary_slot.turf,
                    'slot': primary_slot,
                    'is_offline': True,
                    'is_pdf': True
                }
            else:
                context = {
                    'booking': booking,
                    'payment': payment,
                    'related_bookings': related_bookings,
                    'total_amount': total_amount,
                    'is_offline': False,
                    'is_pdf': True
                }
            
            # Use the same template as the web receipt - PDF 'abc' system
            try:
                html_string = render_to_string('booking/booking_receipt.html', context)
            except:
                # Fallback to pdf_receipt template if booking_receipt doesn't exist
                html_string = render_to_string('booking/pdf_receipt.html', context)
            
            # Generate PDF using WeasyPrint
            font_config = FontConfiguration()
            html_doc = HTML(string=html_string)
            css = CSS(string='''
                @page {
                    size: A4;
                    margin: 1cm;
                }
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }
                
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    line-height: 1.6;
                    color: #1a1a1a;
                    background-color: #f8f9fa;
                    padding: 20px;
                }
                
                .receipt-container {
                    max-width: 800px;
                    width: 100%;
                    margin: 0 auto;
                    background: #ffffff;
                    box-shadow: 0 0 20px rgba(0, 0, 0, 0.1);
                    border-radius: 20px;
                    overflow: hidden;
                    border: 2px solid #e5e7eb;
                }
                
                /* Blue Header Section */
                .receipt-header {
                    background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%);
                    color: white;
                    padding: 30px;
                    position: relative;
                    overflow: hidden;
                }
                
                .header-content {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    position: relative;
                    z-index: 2;
                }
                
                .logo-section {
                    display: flex;
                    align-items: center;
                }
                
                .logo-section h1 {
                    font-size: 2.5rem;
                    font-weight: bold;
                    margin-bottom: 5px;
                    color: white;
                }
                
                .logo-section .book {
                    color: #000;
                }
                
                .logo-section .njoy {
                    color: #dc2626;
                }
                
                .logo-section p {
                    font-size: 0.9rem;
                    opacity: 0.9;
                    margin-bottom: 3px;
                    color: white;
                }
                
                .receipt-info {
                    text-align: right;
                }
                
                .receipt-info h2 {
                    font-size: 1.8rem;
                    font-weight: bold;
                    margin-bottom: 10px;
                    color: white;
                }
                
                .receipt-number {
                    font-size: 1.2rem;
                    font-weight: bold;
                    margin-bottom: 10px;
                    background: rgba(255, 255, 255, 0.2);
                    padding: 8px 12px;
                    border-radius: 8px;
                    display: inline-block;
                }
                
                .receipt-date {
                    font-size: 0.9rem;
                    opacity: 0.9;
                    margin-bottom: 15px;
                }
                
                .booking-receipt-btn {
                    background: #10b981;
                    color: white;
                    padding: 10px 20px;
                    border: none;
                    border-radius: 8px;
                    font-weight: bold;
                    font-size: 0.9rem;
                    text-transform: uppercase;
                }
                
                /* Content Sections */
                .receipt-content {
                    padding: 30px;
                }
                
                .section {
                    margin-bottom: 30px;
                }
                
                .section-title {
                    display: flex;
                    align-items: center;
                    margin-bottom: 20px;
                    font-size: 1.2rem;
                    font-weight: bold;
                    color: #374151;
                }
                
                .section-title::before {
                    content: '';
                    width: 4px;
                    height: 20px;
                    background: #3b82f6;
                    margin-right: 10px;
                    border-radius: 2px;
                }
                
                .customer-info {
                    background: #f8f9fa;
                    padding: 20px;
                    border-radius: 10px;
                }
                
                .customer-details {
                    display: grid;
                    grid-template-columns: 1fr 1fr;
                    gap: 20px;
                }
                
                .customer-detail {
                    margin-bottom: 15px;
                }
                
                .customer-detail-label {
                    font-size: 0.85rem;
                    color: #6b7280;
                    font-weight: 500;
                    margin-bottom: 5px;
                    text-transform: uppercase;
                    letter-spacing: 0.5px;
                }
                
                .customer-detail-value {
                    font-size: 1rem;
                    color: #1f2937;
                    font-weight: 600;
                }
                
                .venue-info {
                    background: #f8f9fa;
                    padding: 20px;
                    border-radius: 10px;
                }
                
                .venue-details {
                    display: grid;
                    grid-template-columns: 1fr 1fr;
                    gap: 20px;
                }
                
                .venue-detail {
                    margin-bottom: 15px;
                }
                
                .venue-detail-label {
                    font-size: 0.85rem;
                    color: #6b7280;
                    font-weight: 500;
                    margin-bottom: 5px;
                    text-transform: uppercase;
                    letter-spacing: 0.5px;
                }
                
                .venue-detail-value {
                    font-size: 1rem;
                    color: #1f2937;
                    font-weight: 600;
                }
                
                .booking-details {
                    background: #f8f9fa;
                    padding: 20px;
                    border-radius: 10px;
                }
                
                .booking-table {
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 20px;
                }
                
                .booking-table th {
                    background: #3b82f6;
                    color: white;
                    padding: 12px;
                    text-align: left;
                    font-weight: 600;
                    font-size: 0.9rem;
                }
                
                .booking-table td {
                    padding: 12px;
                    border-bottom: 1px solid #e5e7eb;
                    font-size: 0.9rem;
                }
                
                .booking-table tr:last-child td {
                    border-bottom: none;
                }
                
                .total-amount {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    padding: 15px;
                    background: #f0f9ff;
                    border-radius: 8px;
                    border: 1px solid #e0f2fe;
                }
                
                .total-label {
                    font-size: 1.1rem;
                    font-weight: bold;
                    color: #0c4a6e;
                }
                
                .total-value {
                    font-size: 1.2rem;
                    font-weight: bold;
                    color: #059669;
                }
                
                .payment-summary {
                    background: #f0f9ff;
                    padding: 20px;
                    border-radius: 10px;
                    margin-top: 20px;
                    border: 1px solid #e0f2fe;
                }
                
                .payment-summary h3 {
                    color: #0c4a6e;
                    margin-bottom: 15px;
                    font-size: 1.1rem;
                }
                
                .payment-row {
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 10px;
                    padding: 8px 0;
                }
                
                .payment-row.total {
                    border-top: 2px solid #0c4a6e;
                    padding-top: 15px;
                    margin-top: 15px;
                    font-weight: bold;
                    font-size: 1.1rem;
                }
                
                .payment-label {
                    color: #374151;
                }
                
                .payment-amount {
                    color: #059669;
                    font-weight: 600;
                }
                
                .payment-confirmed {
                    background: #10b981;
                    color: white;
                    padding: 15px;
                    border-radius: 8px;
                    margin: 20px 0;
                    display: flex;
                    align-items: center;
                }
                
                .payment-confirmed-icon {
                    font-size: 1.5rem;
                    margin-right: 10px;
                }
                
                .payment-confirmed-text {
                    flex: 1;
                }
                
                .payment-confirmed-title {
                    font-weight: bold;
                    font-size: 1.1rem;
                    margin-bottom: 5px;
                }
                
                .payment-confirmed-desc {
                    font-size: 0.9rem;
                    opacity: 0.9;
                }
                
                .important-info {
                    background: #fef3c7;
                    padding: 20px;
                    border-radius: 10px;
                    border: 1px solid #f59e0b;
                }
                
                .important-info h3 {
                    color: #92400e;
                    margin-bottom: 15px;
                    font-size: 1.1rem;
                }
                
                .important-info ul {
                    list-style: none;
                    padding: 0;
                }
                
                .important-info li {
                    margin-bottom: 8px;
                    padding-left: 20px;
                    position: relative;
                    color: #92400e;
                }
                
                .important-info li::before {
                    content: '•';
                    position: absolute;
                    left: 0;
                    color: #f59e0b;
                    font-weight: bold;
                }
                
                /* Footer */
                .receipt-footer {
                    background: #f8f9fa;
                    padding: 20px 30px;
                    text-align: center;
                    border-top: 1px solid #e5e7eb;
                }
                
                .footer-text {
                    color: #6b7280;
                    font-size: 0.9rem;
                    margin-bottom: 10px;
                }
                
                .footer-contact {
                    color: #3b82f6;
                    font-weight: 600;
                }
                ''', font_config=font_config)
            
            pdf_bytes = html_doc.write_pdf(stylesheets=[css], font_config=font_config)
            return pdf_bytes
            
        except Exception as weasyprint_error:
            logger.warning(f"WeasyPrint failed: {weasyprint_error}. Trying ReportLab fallback...")
            
            # Fallback to ReportLab
            try:
                from reportlab.lib.pagesizes import A4
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
                from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                from reportlab.lib.units import inch
                from reportlab.lib import colors
                from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
                from django.conf import settings
                import os
                
                # Create PDF buffer
                buffer = BytesIO()
                doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
                
                # Get styles
                styles = getSampleStyleSheet()
                
                # Custom styles
                title_style = ParagraphStyle(
                    'CustomTitle',
                    parent=styles['Heading1'],
                    fontSize=24,
                    spaceAfter=30,
                    alignment=TA_CENTER,
                    textColor=colors.HexColor('#1e40af')
                )
                
                header_style = ParagraphStyle(
                    'CustomHeader',
                    parent=styles['Heading2'],
                    fontSize=16,
                    spaceAfter=12,
                    textColor=colors.HexColor('#1e40af')
                )
                
                normal_style = ParagraphStyle(
                    'CustomNormal',
                    parent=styles['Normal'],
                    fontSize=12,
                    spaceAfter=6
                )
                
                # Build PDF content
                story = []
                
                # Title
                story.append(Paragraph("BookNJoy Receipt", title_style))
                story.append(Spacer(1, 20))
                
                # Booking details
                if is_offline:
                    primary_slot = booking.get_primary_slot()
                    story.append(Paragraph(f"<b>Turf:</b> {primary_slot.turf.name}", normal_style))
                    story.append(Paragraph(f"<b>Slot:</b> {primary_slot.start_time.strftime('%H:%M')} - {primary_slot.end_time.strftime('%H:%M')}", normal_style))
                    story.append(Paragraph(f"<b>Date:</b> {primary_slot.date}", normal_style))
                else:
                    story.append(Paragraph(f"<b>Booking ID:</b> {booking.id}", normal_style))
                    story.append(Paragraph(f"<b>Customer:</b> {booking.user.get_full_name()}", normal_style))
                    story.append(Paragraph(f"<b>Phone:</b> {booking.user.phone}", normal_style))
                
                story.append(Spacer(1, 20))
                
                # Payment details
                if payment:
                    story.append(Paragraph("Payment Details", header_style))
                    story.append(Paragraph(f"<b>Payment ID:</b> {payment.razorpay_payment_id}", normal_style))
                    story.append(Paragraph(f"<b>Amount:</b> ₹{payment.amount}", normal_style))
                    story.append(Paragraph(f"<b>Status:</b> {payment.status}", normal_style))
                
                story.append(Spacer(1, 20))
                
                # Booking slots table
                if related_bookings:
                    story.append(Paragraph("Booking Details", header_style))
                    
                    # Create table data
                    table_data = [['Turf', 'Slot', 'Date', 'Price']]
                    for related_booking in related_bookings:
                        primary_slot = related_booking.get_primary_slot()
                        table_data.append([
                            primary_slot.turf.name,
                            f"{primary_slot.start_time.strftime('%H:%M')} - {primary_slot.end_time.strftime('%H:%M')}",
                            primary_slot.date.strftime('%Y-%m-%d'),
                            f"₹{related_booking.slot_price}"
                        ])
                    
                    # Create table
                    table = Table(table_data)
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 12),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    
                    story.append(table)
                    story.append(Spacer(1, 20))
                
                # Total amount
                if total_amount:
                    story.append(Paragraph(f"<b>Total Amount: ₹{total_amount}</b>", normal_style))
                
                # Build PDF
                doc.build(story)
                pdf_bytes = buffer.getvalue()
                buffer.close()
                
                logger.info("PDF generated successfully using ReportLab fallback")
                return pdf_bytes
                
            except Exception as reportlab_error:
                logger.error(f"ReportLab fallback also failed: {reportlab_error}")
                return None