from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from .models import AirRoute, AirBooking
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO


@login_required
def air_home(request):
    """Display all available air routes with search and filter functionality"""
    routes = AirRoute.objects.all()
    
    # Initialize filter context
    current_filters = {
        'origin': '',
        'destination': '',
        'departure_date': '',
        'seat_classes_filter': [],
        'departure_time_filter': ''
    }
    
    # Search filters
    origin = request.GET.get('origin', '').strip()
    destination = request.GET.get('destination', '').strip()
    departure_date = request.GET.get('departure_date', '').strip()
    
    if origin:
        routes = routes.filter(origin__icontains=origin)
        current_filters['origin'] = origin
    
    if destination:
        routes = routes.filter(destination__icontains=destination)
        current_filters['destination'] = destination
    
    if departure_date:
        from datetime import datetime
        try:
            date_obj = datetime.strptime(departure_date, '%Y-%m-%d').date()
            routes = routes.filter(departure_time__date__gte=date_obj)
            current_filters['departure_date'] = departure_date
        except ValueError:
            pass
    
    # Seat class filter
    seat_classes = request.GET.getlist('seat_class')
    if seat_classes:
        from django.db.models import Q
        query = Q()
        for seat_class in seat_classes:
            if seat_class == 'economy':
                query |= Q(economy_seats__gt=0)
            elif seat_class == 'premium_economy':
                query |= Q(premium_economy_seats__gt=0)
            elif seat_class == 'business':
                query |= Q(business_seats__gt=0)
            elif seat_class == 'first_class':
                query |= Q(first_class_seats__gt=0)
        routes = routes.filter(query)
        current_filters['seat_classes_filter'] = seat_classes
    
    # Departure time filter
    departure_time = request.GET.get('departure_time', '').strip()
    if departure_time:
        from datetime import time
        if departure_time == 'morning':
            routes = routes.filter(departure_time__time__gte=time(6, 0), departure_time__time__lt=time(12, 0))
        elif departure_time == 'afternoon':
            routes = routes.filter(departure_time__time__gte=time(12, 0), departure_time__time__lt=time(18, 0))
        elif departure_time == 'evening':
            routes = routes.filter(departure_time__time__gte=time(18, 0), departure_time__time__lt=time(23, 59))
        elif departure_time == 'night':
            routes = routes.filter(departure_time__time__gte=time(0, 0), departure_time__time__lt=time(6, 0))
        current_filters['departure_time_filter'] = departure_time
    
    context = {
        'routes': routes,
        'current_filters': current_filters
    }
    
    return render(request, 'air/air_Home.html', context)


def get_seat_info_air(request, route_id, seat_class):
    """API endpoint to get seat availability and price for a specific class"""
    try:
        route = AirRoute.objects.get(id=route_id)

        # Get booked seats for this class
        booked_count = AirBooking.objects.filter(
            route=route,
            seat_class=seat_class,
            status__in=['reserved', 'paid']
        ).aggregate(total=models.Sum('seats_reserved'))['total'] or 0

        if seat_class == 'economy':
            total_seats = route.economy_seats
            price = route.economy_price
        elif seat_class == 'premium_economy':
            total_seats = route.premium_economy_seats
            price = route.premium_economy_price
        elif seat_class == 'business':
            total_seats = route.business_seats
            price = route.business_price
        elif seat_class == 'first_class':
            total_seats = route.first_class_seats
            price = route.first_class_price
        else:
            total_seats = 0
            price = 0

        available_seats = total_seats - booked_count

        return JsonResponse({
            'available_seats': available_seats,
            'total_seats': total_seats,
            'price': float(price)
        })
    except AirRoute.DoesNotExist:
        return JsonResponse({'error': 'Route not found'}, status=404)


@login_required
def book_air_ticket(request, route_id):
    """Handle air ticket booking - simpler than train, no seat visualization"""
    route = get_object_or_404(AirRoute, id=route_id)
    
    # Get seat class from query parameters
    seat_class = request.GET.get('seat_class', 'economy')
    
    # Get seat info based on class
    seat_info_map = {
        'economy': (route.economy_seats, route.economy_price),
        'premium_economy': (route.premium_economy_seats, route.premium_economy_price),
        'business': (route.business_seats, route.business_price),
        'first_class': (route.first_class_seats, route.first_class_price),
    }
    
    total_seats, price = seat_info_map.get(seat_class, (0, 0))
    
    # Calculate available seats
    booked_count = AirBooking.objects.filter(
        route=route,
        seat_class=seat_class,
        status__in=['reserved', 'paid']
    ).aggregate(total=models.Sum('seats_reserved'))['total'] or 0
    
    available_seats = total_seats - booked_count

    if request.method == "POST":
        name = request.POST.get('name')
        email = request.POST.get('email')
        seat_class = request.POST.get('seat_class')
        seats_booked = int(request.POST.get('seats', 0))

        if seats_booked <= 0:
            messages.error(request, "Please select at least one seat.")
            return redirect('book_air_ticket', route_id=route_id)

        # Recalculate available seats for selected class
        seat_info_map = {
            'economy': (route.economy_seats, route.economy_price),
            'premium_economy': (route.premium_economy_seats, route.premium_economy_price),
            'business': (route.business_seats, route.business_price),
            'first_class': (route.first_class_seats, route.first_class_price),
        }
        
        total_seats, price = seat_info_map.get(seat_class, (0, 0))
        
        booked_count = AirBooking.objects.filter(
            route=route,
            seat_class=seat_class,
            status__in=['reserved', 'paid']
        ).aggregate(total=models.Sum('seats_reserved'))['total'] or 0
        
        available_seats = total_seats - booked_count

        # Check if user already has a reservation
        existing_bookings = AirBooking.objects.filter(
            email=email,
            route=route,
            seat_class=seat_class,
            status__in=['reserved', 'paid']
        )
        
        if existing_bookings.exists():
            messages.error(request, "You already have a reservation for this flight and class. Please check your booking history.")
            return redirect('booking_history')

        if seats_booked > available_seats:
            messages.error(request, "Not enough seats available.")
            return redirect('book_air_ticket', route_id=route_id)

        total_price = price * seats_booked

        # Create booking with 'reserved' status
        booking = AirBooking.objects.create(
            name=name,
            email=email,
            route=route,
            seat_class=seat_class,
            seats_reserved=seats_booked,
            seat_numbers=f"{seat_class.upper()}-{seats_booked}",  # Simple seat numbering
            total_price=total_price,
            status='reserved'
        )

        messages.success(request, "Seats reserved successfully! Please complete payment.")
        return redirect('air_ticket_confirmation', booking_id=booking.id)

    context = {
        'route': route,
        'seat_class': seat_class,
        'available_seats': available_seats,
        'total_seats': total_seats,
        'price': price,
    }
    return render(request, 'air/book_air_ticket.html', context)


@login_required
def air_ticket_confirmation(request, booking_id):
    """Show air ticket confirmation details"""
    booking = get_object_or_404(AirBooking, id=booking_id)

    context = {
        'booking': booking,
        'booking_id': booking_id,
        'name': booking.name,
        'email': booking.email,
        'route': booking.route,
        'seat_class': booking.seat_class,
        'seats': booking.seats_reserved,
        'total_price': booking.total_price,
    }

    return render(request, 'air/ticket_con_air.html', context)


@login_required
def air_payment_page(request, booking_id):
    """Handle payment page for air tickets"""
    booking = get_object_or_404(AirBooking, id=booking_id)

    # Check if already paid
    if booking.status == 'paid':
        messages.info(request, "This booking is already paid.")
        return redirect('booking_history')

    # Render payment selection page
    return render(request, 'air/payment.html', {'booking': booking})


@login_required
def cancel_air_ticket(request, booking_id):
    """Cancel an air ticket"""
    booking = get_object_or_404(AirBooking, id=booking_id)

    if booking.status == 'paid':
        messages.error(request, "You cannot cancel a paid ticket.")
        return redirect('booking_history')

    # Update booking status to 'canceled'
    booking.status = 'canceled'
    booking.save()

    messages.success(request, "Your ticket has been successfully canceled.")
    return redirect('booking_history')


def search_air(request):
    """Search air routes by destination"""
    query = request.GET.get('query', '')
    routes = AirRoute.objects.filter(destination__icontains=query)
    return render(request, 'air/search_air.html', {'routes': routes, 'query': query})


@login_required
def download_air_ticket_pdf(request, booking_id):
    """Download air ticket as PDF with gorgeous design"""
    booking = get_object_or_404(AirBooking, id=booking_id)
    
    # Only allow PDF download for paid tickets
    if booking.status != 'paid':
        messages.error(request, "PDF download is only available for paid tickets.")
        return redirect('booking_history')
    
    # Create PDF buffer
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Define colors
    primary_color = (0.4, 0.27, 0.93)  # Purple #667eea
    secondary_color = (0.46, 0.29, 0.64)  # Dark purple #764ba2
    accent_color = (0.06, 0.72, 0.41)  # Green #10b981
    text_dark = (0.12, 0.16, 0.23)  # Dark text
    text_light = (0.39, 0.45, 0.55)  # Light text
    
    # Header with gradient effect (simulated with rectangles)
    p.setFillColorRGB(*primary_color)
    p.rect(0, height - 120, width, 120, fill=True, stroke=False)
    
    # Company name
    p.setFillColorRGB(1, 1, 1)  # White
    p.setFont("Helvetica-Bold", 32)
    p.drawString(50, height - 60, "BOOK IT NOW")
    
    p.setFont("Helvetica", 12)
    p.drawString(50, height - 85, "Your Trusted Travel Partner")
    
    # Ticket type badge
    p.setFillColorRGB(*accent_color)
    p.roundRect(width - 180, height - 90, 130, 35, 5, fill=True, stroke=False)
    p.setFillColorRGB(1, 1, 1)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(width - 165, height - 78, "FLIGHT TICKET")
    
    # Booking ID in top right
    p.setFont("Helvetica", 10)
    p.drawString(width - 180, height - 105, f"Booking ID: #{booking.id}")
    
    # Main content area with border
    y_pos = height - 160
    
    # Passenger Information Section
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, y_pos, "Passenger Information")
    
    # Decorative line under section title
    p.setStrokeColorRGB(*primary_color)
    p.setLineWidth(2)
    p.line(50, y_pos - 5, 250, y_pos - 5)
    
    y_pos -= 35
    p.setFont("Helvetica", 11)
    p.setFillColorRGB(*text_light)
    p.drawString(50, y_pos, "Name:")
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(150, y_pos, booking.name)
    
    y_pos -= 25
    p.setFont("Helvetica", 11)
    p.setFillColorRGB(*text_light)
    p.drawString(50, y_pos, "Email:")
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(150, y_pos, booking.email)
    
    # Flight Details Section
    y_pos -= 50
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, y_pos, "Flight Details")
    
    p.setStrokeColorRGB(*primary_color)
    p.setLineWidth(2)
    p.line(50, y_pos - 5, 200, y_pos - 5)
    
    # Route with airplane icon
    y_pos -= 40
    p.setFont("Helvetica-Bold", 20)
    p.setFillColorRGB(*primary_color)
    p.drawString(50, y_pos, booking.route.origin)
    p.setFont("Helvetica", 16)
    p.drawString(180, y_pos + 2, "✈")
    p.setFont("Helvetica-Bold", 20)
    p.drawString(210, y_pos, booking.route.destination)
    
    # Airline
    y_pos -= 35
    p.setFont("Helvetica", 11)
    p.setFillColorRGB(*text_light)
    p.drawString(50, y_pos, "Airline:")
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(150, y_pos, booking.route.airline_name)
    
    # Departure
    y_pos -= 25
    p.setFont("Helvetica", 11)
    p.setFillColorRGB(*text_light)
    p.drawString(50, y_pos, "Departure:")
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(150, y_pos, booking.route.departure_time.strftime('%B %d, %Y - %I:%M %p'))
    
    # Seat class with icon
    y_pos -= 25
    p.setFont("Helvetica", 11)
    p.setFillColorRGB(*text_light)
    p.drawString(50, y_pos, "Class:")
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 11)
    seat_class_display = booking.seat_class.replace('_', ' ').title()
    if booking.seat_class == 'economy':
        seat_class_display = "🪑 " + seat_class_display
    elif booking.seat_class == 'premium_economy':
        seat_class_display = "🛋️ " + seat_class_display
    elif booking.seat_class == 'business':
        seat_class_display = "💼 " + seat_class_display
    else:
        seat_class_display = "👑 " + seat_class_display
    p.drawString(150, y_pos, seat_class_display)
    
    # Seats
    y_pos -= 25
    p.setFont("Helvetica", 11)
    p.setFillColorRGB(*text_light)
    p.drawString(50, y_pos, "Seats:")
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(150, y_pos, f"{booking.seats_reserved} ({booking.seat_numbers})")
    
    # Price box with background
    y_pos -= 50
    p.setFillColorRGB(*accent_color)
    p.roundRect(40, y_pos - 15, 250, 50, 8, fill=True, stroke=False)
    
    p.setFillColorRGB(1, 1, 1)
    p.setFont("Helvetica", 12)
    p.drawString(55, y_pos + 15, "Total Amount Paid")
    p.setFont("Helvetica-Bold", 22)
    p.drawString(55, y_pos - 5, f"৳{booking.total_price}")
    
    # Status badge
    p.setFillColorRGB(0.82, 0.98, 0.9)  # Light green background
    p.roundRect(width - 180, y_pos - 15, 130, 50, 8, fill=True, stroke=False)
    
    p.setFillColorRGB(*accent_color)
    p.setFont("Helvetica", 12)
    p.drawString(width - 165, y_pos + 15, "Status")
    p.setFont("Helvetica-Bold", 18)
    p.drawString(width - 165, y_pos - 5, "✓ PAID")
    
    # Important notice box
    y_pos -= 90
    p.setStrokeColorRGB(*text_light)
    p.setLineWidth(1)
    p.setDash(3, 3)
    p.rect(40, y_pos - 60, width - 80, 70, fill=False, stroke=True)
    p.setDash()  # Reset to solid line
    
    p.setFillColorRGB(*text_dark)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(55, y_pos - 15, "Important Information:")
    
    p.setFont("Helvetica", 9)
    p.setFillColorRGB(*text_light)
    p.drawString(55, y_pos - 30, "• Please arrive at the airport at least 2 hours before departure")
    p.drawString(55, y_pos - 45, "• Carry a valid photo ID for verification")
    p.drawString(55, y_pos - 60, "• This is an e-ticket. Please present this document at check-in")
    
    # Footer
    y_pos = 80
    p.setStrokeColorRGB(*text_light)
    p.setLineWidth(0.5)
    p.line(50, y_pos, width - 50, y_pos)
    
    p.setFillColorRGB(*text_light)
    p.setFont("Helvetica", 9)
    p.drawString(50, y_pos - 20, "Thank you for choosing Book It Now!")
    p.drawString(50, y_pos - 35, "For support, contact us at support@bookitnow.com | +880-1234-567890")
    
    p.setFont("Helvetica-Oblique", 8)
    p.drawString(width - 250, y_pos - 20, "This is a computer-generated ticket.")
    p.drawString(width - 250, y_pos - 35, "No signature required.")
    
    # Barcode simulation (decorative)
    p.setStrokeColorRGB(*text_dark)
    p.setLineWidth(2)
    barcode_x = width / 2 - 60
    for i in range(15):
        if i % 3 == 0:
            p.line(barcode_x + (i * 8), 30, barcode_x + (i * 8), 50)
    
    p.setFont("Helvetica", 8)
    p.drawString(barcode_x, 15, f"BOOKING-{booking.id:06d}")
    
    p.showPage()
    p.save()
    
    # Get PDF value
    buffer.seek(0)
    
    # Create HTTP response with PDF
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="flight_ticket_{booking.id}.pdf"'
    
    return response
