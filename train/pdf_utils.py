from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfgen import canvas
from io import BytesIO
import os
from django.conf import settings

class WatermarkCanvas(canvas.Canvas):
    """Custom canvas to add watermark"""
    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        
    def showPage(self):
        # Add watermark - lighter and smaller
        self.saveState()
        self.setFont('Helvetica-Bold', 50)
        self.setFillColor(colors.HexColor('#f5f5f5'))  # Very light gray
        self.translate(300, 400)
        self.rotate(45)
        self.drawCentredString(0, 0, 'BOOK_IT_NOW')
        self.restoreState()
        canvas.Canvas.showPage(self)

def generate_train_ticket_pdf(booking):
    """Generate beautiful PDF ticket for train booking"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        topMargin=0.5*inch,
        bottomMargin=0.5*inch,
        leftMargin=0.75*inch,
        rightMargin=0.75*inch
    )
    elements = []
    styles = getSampleStyleSheet()
    
    # Add logo at top left - more compact
    logo_path = os.path.join(settings.BASE_DIR, 'static', 'mainlogo.png')
    if os.path.exists(logo_path):
        logo = Image(logo_path, width=1.2*inch, height=0.4*inch)
        logo.hAlign = 'LEFT'
        elements.append(logo)
        elements.append(Spacer(1, 0.15*inch))
    
    # Company name centered - better color
    company_style = ParagraphStyle(
        'Company',
        parent=styles['Normal'],
        fontSize=20,
        textColor=colors.HexColor('#1e293b'),  # Dark gray/black instead of purple
        spaceAfter=8,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    company = Paragraph("BOOK_IT_NOW", company_style)
    elements.append(company)
    
    tagline_style = ParagraphStyle(
        'Tagline',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#64748b'),  # Medium gray
        spaceAfter=25,
        alignment=TA_CENTER,
        fontName='Helvetica-Oblique'
    )
    tagline = Paragraph("Your Journey, Our Priority", tagline_style)
    elements.append(tagline)
    
    # Title with icon
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=colors.HexColor('#764ba2'),
        spaceAfter=10,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    title = Paragraph("🚂 TRAIN TICKET", title_style)
    elements.append(title)
    
    # Booking ID
    booking_id_style = ParagraphStyle(
        'BookingID',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.grey,
        spaceAfter=25,
        alignment=TA_CENTER
    )
    booking_id = Paragraph(f"Booking ID: #{booking.id:06d}", booking_id_style)
    elements.append(booking_id)
    
    # Ticket details with enhanced styling
    data = [
        ['Route:', f"{booking.route.origin} → {booking.route.destination}"],
        ['Train Number:', f"TRAIN-{booking.route.id:04d}"],
        ['Departure:', booking.route.departure_time.strftime("%b %d, %Y - %I:%M %p")],
        ['Passenger:', booking.name],
        ['Email:', booking.email],
        ['Class:', booking.seat_class.replace('_', ' ').title()],
        ['Boggie:', booking.boggie],
        ['Seats:', booking.seat_numbers],
        ['Total Seats:', str(booking.seats_reserved)],
        ['Status:', booking.status.upper()],
        ['Total Price:', f"৳{booking.total_price:.2f}"],
    ]
    
    table = Table(data, colWidths=[2.2*inch, 4*inch])
    table.setStyle(TableStyle([
        # Header row styling
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#764ba2')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        
        # Data styling
        ('BACKGROUND', (1, 0), (1, -1), colors.HexColor('#f8f9fa')),
        ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#1e293b')),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        
        # Highlight important rows
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#764ba2')),  # Route
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        
        ('BACKGROUND', (0, 9), (-1, 9), colors.HexColor('#10b981')),  # Status
        ('TEXTCOLOR', (0, 9), (-1, 9), colors.white),
        ('FONTNAME', (0, 9), (-1, 9), 'Helvetica-Bold'),
        
        ('BACKGROUND', (0, 10), (-1, 10), colors.HexColor('#f59e0b')),  # Price
        ('TEXTCOLOR', (0, 10), (-1, 10), colors.white),
        ('FONTNAME', (0, 10), (-1, 10), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 10), (-1, 10), 14),
        
        # General styling
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
        ('TOPPADDING', (0, 0), (-1, -1), 14),
        ('GRID', (0, 0), (-1, -1), 1.5, colors.HexColor('#e5e7eb')),
        ('ROUNDEDCORNERS', [10, 10, 10, 10]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    
    elements.append(table)
    elements.append(Spacer(1, 0.4*inch))
    
    # Important notice box
    notice_style = ParagraphStyle(
        'Notice',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#dc2626'),
        spaceAfter=10,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    notice = Paragraph("⚠️ Please arrive 30 minutes before departure", notice_style)
    elements.append(notice)
    
    elements.append(Spacer(1, 0.3*inch))
    
    # Footer
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#764ba2'),
        spaceAfter=5,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    footer = Paragraph("Thank you for choosing Book It Now!", footer_style)
    elements.append(footer)
    
    footer2_style = ParagraphStyle(
        'Footer2',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.grey,
        alignment=TA_CENTER,
        fontName='Helvetica-Oblique'
    )
    footer2 = Paragraph("Have a safe and pleasant journey! 🌟", footer2_style)
    elements.append(footer2)
    
    # Build PDF with watermark
    doc.build(elements, canvasmaker=WatermarkCanvas)
    buffer.seek(0)
    return buffer

