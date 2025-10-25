from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from .models import LaunchRoute, LaunchBooking
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from io import BytesIO

@login_required
def launch_home(request):
    """Display launch routes with search and filter functionality"""
    routes = LaunchRoute.objects.all()
    
    # Initialize filter tracking
    current_filters = {
        'origin': '',
        'destination': '',
        'departure_date': '',
        'seat_classes_filter': [],
        'departure_time_filter': ''
    }
    
    # Search functionality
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
        try:
            date_obj = datetime.strptime(departure_date, '%Y-%m-%d').date()
            routes = routes.filter(departure_time__date__gte=date_obj)
            current_filters['departure_date'] = departure_date
        except ValueError:
            pass
    
    # Seat class filter
    seat_classes = request.GET.getlist('seat_class')
    if seat_classes:
        current_filters['seat_classes_filter'] = seat_classes
        # Filter routes that have availability in selected seat classes
        q_objects = Q()
        for seat_class in seat_classes:
            if seat_class == 'single_cabin':
                q_objects |= Q(total_single_cabins__gt=0)
            elif seat_class == 'double_cabin':
                q_objects |= Q(total_double_cabins__gt=0)
            elif seat_class == 'ac_chair':
                q_objects |= Q(total_ac_seats__gt=0)
            elif seat_class == 'normal_chair':
                q_objects |= Q(total_normal_seats__gt=0)
        if q_objects:
            routes = routes.filter(q_objects)
    
    # Departure time filter
    departure_time = request.GET.get('departure_time', '').strip()
    if departure_time:
        current_filters['departure_time_filter'] = departure_time
        if departure_time == 'morning':
            routes = routes.filter(departure_time__hour__gte=6, departure_time__hour__lt=12)
        elif departure_time == 'afternoon':
            routes = routes.filter(departure_time__hour__gte=12, departure_time__hour__lt=18)
        elif departure_time == 'evening':
            routes = routes.filter(departure_time__hour__gte=18, departure_time__hour__lt=24)
        elif departure_time == 'night':
            routes = routes.filter(departure_time__hour__gte=0, departure_time__hour__lt=6)
    
    context = {
        'routes': routes,
        'current_filters': current_filters
    }
    return render(request, 'launch/launch_home.html', context)


def get_seat_info_launch(request, route_id, seat_class):
    """Get available seats and price for a specific seat class"""
    try:
        route = LaunchRoute.objects.get(id=route_id)

        if seat_class == 'single_cabin':
            available_cabins = route.get_available_single_cabins()
            available_seats = len(available_cabins)
            price = f"৳{route.single_cabin_price}"
        elif seat_class == 'double_cabin':
            available_cabins = route.get_available_double_cabins()
            available_seats = len(available_cabins)
            price = f"৳{route.double_cabin_price}"
        elif seat_class == 'ac_chair':
            available_seats_list = route.get_available_ac_seats()
            available_seats = len(available_seats_list)
            price = f"৳{route.ac_chair_price}"
        elif seat_class == 'normal_chair':
            available_seats_list = route.get_available_normal_seats()
            available_seats = len(available_seats_list)
            price = f"৳{route.normal_chair_price}"
        else:
            available_seats = 0
            price = "৳0"

        return JsonResponse({
            'available_seats': available_seats,
            'price': price
        })
    except LaunchRoute.DoesNotExist:
        return JsonResponse({'error': 'Route not found'}, status=404)


def book_launch_ticket(request, route_id):
    route = get_object_or_404(LaunchRoute, id=route_id)

    # Get seat class from query parameters or default to 'single_cabin'
    seat_class = request.GET.get('seat_class', 'single_cabin')

    # Fetch seat info based on the seat class
    if seat_class == 'single_cabin':
        available_list = route.get_available_single_cabins()
        available_seats = len(available_list)
        price = route.single_cabin_price
    elif seat_class == 'double_cabin':
        available_list = route.get_available_double_cabins()
        available_seats = len(available_list)
        price = route.double_cabin_price
    elif seat_class == 'ac_chair':
        available_list = route.get_available_ac_seats()
        available_seats = len(available_list)
        price = route.ac_chair_price
    elif seat_class == 'normal_chair':
        available_list = route.get_available_normal_seats()
        available_seats = len(available_list)
        price = route.normal_chair_price
    else:
        available_seats = 0
        price = 0
        available_list = []

    if request.method == "POST":
        name = request.POST.get('name')
        email = request.POST.get('email')
        seat_class = request.POST.get('seat_class')
        selected_seats_str = request.POST.get('selected_seats', '')
        
        if not selected_seats_str:
            messages.error(request, "Please select at least one seat.")
            return redirect('book_launch_ticket', route_id=route_id)
        
        selected_seats_list = selected_seats_str.split(',')
        seats_booked = len(selected_seats_list)

        # Recalculate available seats and price based on POST seat_class
        if seat_class == 'single_cabin':
            available_list_post = route.get_available_single_cabins()
            available_seats_post = len(available_list_post)
            price = route.single_cabin_price
        elif seat_class == 'double_cabin':
            available_list_post = route.get_available_double_cabins()
            available_seats_post = len(available_list_post)
            price = route.double_cabin_price
        elif seat_class == 'ac_chair':
            available_list_post = route.get_available_ac_seats()
            available_seats_post = len(available_list_post)
            price = route.ac_chair_price
        elif seat_class == 'normal_chair':
            available_list_post = route.get_available_normal_seats()
            available_seats_post = len(available_list_post)
            price = route.normal_chair_price
        else:
            available_seats_post = 0
            price = 0

        if seats_booked > available_seats_post:
            messages.error(request, "Not enough seats available.")
            return redirect('book_launch_ticket', route_id=route_id)

        # Verify selected seats are actually available (race condition check)
        selected_seats_list = selected_seats_str.split(',')
        unavailable_seats = [seat for seat in selected_seats_list if seat not in available_list_post]
        
        if unavailable_seats:
            messages.error(request, f"Sorry! Seats {', '.join(unavailable_seats)} are no longer available. They may have been booked by another user.")
            return redirect('book_launch_ticket', route_id=route_id)

        # Check if THIS USER already has a booking with ANY of these SPECIFIC seat numbers
        user_existing_bookings = LaunchBooking.objects.filter(
            route=route,
            email=email,
            seat_class=seat_class,
            status__in=['reserved', 'paid']
        )
        
        # Check if any of the selected seats are already in user's existing bookings
        for existing_booking in user_existing_bookings:
            if existing_booking.seat_numbers:
                existing_seats = existing_booking.seat_numbers.split(',')
                duplicate_seats = [seat for seat in selected_seats_list if seat in existing_seats]
                
                if duplicate_seats:
                    messages.error(request, f"You already have a booking with seat(s): {', '.join(duplicate_seats)}. Please go to your booking history to manage it or select different seats.")
                    return redirect('launch_ticket_confirmation', booking_id=existing_booking.id)

        total_price = price * seats_booked

        # Create a new booking with 'reserved' status
        booking = LaunchBooking.objects.create(
            route=route,
            seat_class=seat_class,
            seat_numbers=selected_seats_str,  # Store the actual seat numbers
            seats_reserved=seats_booked,
            total_price=total_price,
            name=name,
            email=email,
            status='reserved'  # Initially reserved until payment
        )

        # DO NOT mark seats as booked yet - only mark when payment is successful
        # This prevents seat blocking without payment

        messages.success(request, "Seats reserved! Please review your booking and proceed to payment.")
        # Redirect to confirmation page first, then user can proceed to payment
        return redirect('launch_ticket_confirmation', booking_id=booking.id)

    # Get ALL cabins/seats (not just available) to show booked ones as disabled
    if seat_class == 'single_cabin':
        all_left = [f'S-L{i}' for i in range(1, 6)]
        all_right = [f'S-R{i}' for i in range(1, 6)]
        all_seats_list = []
    elif seat_class == 'double_cabin':
        all_left = [f'D-L{i}' for i in range(1, 4)]
        all_right = [f'D-R{i}' for i in range(1, 3)]
        all_seats_list = []
    elif seat_class == 'ac_chair':
        all_left = []
        all_right = []
        # Generate all AC seats (AC-1 to AC-50)
        all_seats_list = [f'AC-{i}' for i in range(1, route.total_ac_seats + 1)]
    elif seat_class == 'normal_chair':
        all_left = []
        all_right = []
        # Generate all Normal seats (N-1 to N-60)
        all_seats_list = [f'N-{i}' for i in range(1, route.total_normal_seats + 1)]
    else:
        all_left = []
        all_right = []
        all_seats_list = []
    
    # Separate left and right cabins for proper display
    left_cabins = [cabin for cabin in available_list if '-L' in cabin]
    right_cabins = [cabin for cabin in available_list if '-R' in cabin]
    
    context = {
        'route': route,
        'seat_class': seat_class,
        'available_seats': available_seats,
        'available_list': available_list,
        'left_cabins': left_cabins,
        'right_cabins': right_cabins,
        'all_left_cabins': all_left,
        'all_right_cabins': all_right,
        'all_seats_list': all_seats_list,
        'price': price,
    }
    return render(request, 'launch/book_launch_ticket_new.html', context)


def launch_payment_page(request, booking_id):
    """Handle the payment page for launch tickets."""
    
    # Retrieve the booking object by booking_id
    booking = get_object_or_404(LaunchBooking, id=booking_id)

    if request.method == 'POST':
        # Check if seats are still available (not already paid by someone else)
        seat_list = booking.seat_numbers.split(',')
        
        # Get all paid bookings for this route and seat class
        paid_bookings = LaunchBooking.objects.filter(
            route=booking.route,
            seat_class=booking.seat_class,
            status='paid'
        ).exclude(id=booking.id)
        
        # Get all paid seat numbers
        paid_seats = []
        for paid_booking in paid_bookings:
            if paid_booking.seat_numbers:
                paid_seats.extend(paid_booking.seat_numbers.split(','))
        
        # Check if any of the reserved seats are already paid
        conflicting_seats = [seat for seat in seat_list if seat in paid_seats]
        
        if conflicting_seats:
            # Someone else paid for these seats first!
            messages.error(request, f"Sorry! Seats {', '.join(conflicting_seats)} were already booked by another user. Please select different seats.")
            
            # Cancel this booking
            booking.status = 'canceled'
            booking.save()
            
            return redirect('book_launch_ticket', route_id=booking.route.id)
        
        # Seats are still available - proceed with payment
        booking.status = 'paid'  # Update status to 'paid'
        booking.save()
        
        # NOW mark seats as booked (only when payment is successful)
        route = booking.route
        if booking.seat_class == 'single_cabin':
            route.mark_single_cabin_booked(seat_list)
        elif booking.seat_class == 'double_cabin':
            route.mark_double_cabin_booked(seat_list)
        elif booking.seat_class == 'ac_chair':
            route.mark_ac_seat_booked(seat_list)
        elif booking.seat_class == 'normal_chair':
            route.mark_normal_seat_booked(seat_list)

        # Send a success message to the user
        messages.success(request, "Payment successful! Your booking is confirmed.")

        # Redirect to a payment success page or booking confirmation page
        return render(request, 'launch/payment_success.html', {'booking': booking})

    # Render the payment page for the user to view their booking details
    return render(request, 'launch/payment.html', {'booking': booking})


def search_launch(request):
    query = request.GET.get('query', '')  # Get search query from the request
    routes = LaunchRoute.objects.filter(destination__icontains=query)  # Filter routes based on the query
    return render(request, 'launch/search_launch.html', {'routes': routes, 'query': query})


def reserve_ticket(request, route_id):
    # Retrieve the route object
    route = get_object_or_404(LaunchRoute, id=route_id)

    # Get the seat class from the GET parameters or fallback to default 'ac'
    seat_class = request.GET.get('seat_class', 'cabin')

    # Fetch seat info based on the seat class
    seat_info = {
        'cabin': (route.cabin_class, route.cabin_price),
        'ac_chair': (route.ac_chair_class, route.ac_chair_price),
        'non_ac_chair': (route.chair_class, route.chair_price),
    }
    available_seats, price = seat_info.get(seat_class, (0, 0))

    if request.method == "POST":
        # Get the booking data from the POST request
        name = request.POST.get('name')
        email = request.POST.get('email')
        seat_class = request.POST.get('seat_class')
        seats_booked = int(request.POST.get('seats'))

        # Check if enough seats are available
        if seats_booked > available_seats:
            messages.error(request, "Not enough seats available.")
            return redirect('book_launch_ticket', route_id=route_id)

        # Calculate the total price
        total_price = price * seats_booked

        # Create a new booking record in the database
        booking = AirBooking.objects.create(
            name=name,
            email=email,
            route=route,
            seat_class=seat_class,
            seats_reserved=seats_booked,
            total_price=total_price
        )

        # Update the available seat count in the TrainRoute model
        setattr(route, f"{seat_class}_seats", available_seats - seats_booked)
        route.save()

        # Success message
        messages.success(request, "Ticket booked successfully!")

        # Render the confirmation page with booking details
        return render(request, 'launch/ticket_con_launch.html', {
            'name': name,
            'email': email,
            'route': route,
            'seat_class': seat_class,
            'seats': seats_booked,
            'total_price': total_price,
        })

    # If the request method is not POST (maybe an error or invalid access), redirect back to booking page
    return redirect('book_launch_ticket', route_id=route_id)


def launch_ticket_confirmation(request, booking_id):
    """Show launch ticket confirmation details for a specific booking."""
    booking = get_object_or_404(LaunchBooking, id=booking_id)
    context = {
        'booking': booking,
    }
    return render(request, 'launch/ticket_confirmation.html', context)

def cancel_launch_ticket(request, booking_id):
    """Cancel a launch ticket and restore seat availability."""

    # Get the booking object by ID
    booking = get_object_or_404(LaunchBooking, id=booking_id)

    # Only allow cancellation if the booking status is 'paid' or 'reserved'
    if booking.status not in ['paid', 'reserved']:
        messages.error(request, "Only paid or reserved tickets can be canceled.")
        return redirect('booking_history')

    # Get the associated route to restore seats
    route = booking.route
    seat_list = booking.seat_numbers.split(',')

    # Only restore seats if the booking was paid (reserved seats were never marked as booked)
    if booking.status == 'paid':
        # Restore the seats based on seat class
        if booking.seat_class == 'single_cabin':
            route.restore_single_cabin(seat_list)
        elif booking.seat_class == 'double_cabin':
            route.restore_double_cabin(seat_list)
        elif booking.seat_class == 'ac_chair':
            route.restore_ac_seat(seat_list)
        elif booking.seat_class == 'normal_chair':
            route.restore_normal_seat(seat_list)

    # Update booking status to 'canceled'
    booking.status = 'canceled'
    booking.save()

    # Display success message and redirect to booking history page or confirmation page
    messages.success(request, "Your ticket has been successfully canceled.")
    return redirect('booking_history')


def download_launch_ticket_pdf(request, booking_id):
    """Generate and download launch ticket as PDF"""
    booking = get_object_or_404(LaunchBooking, id=booking_id)
    
    # Create a file-like buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object using the buffer as its "file"
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Draw header
    p.setFont("Helvetica-Bold", 24)
    p.drawCentredString(width / 2, height - 50, "BOOK IT NOW")
    
    p.setFont("Helvetica-Bold", 18)
    p.drawCentredString(width / 2, height - 80, "Launch Ticket Confirmation")
    
    # Draw a line
    p.line(50, height - 100, width - 50, height - 100)
    
    # Booking details
    y = height - 140
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, f"Booking ID: {booking.id}")
    
    y -= 30
    p.setFont("Helvetica", 11)
    p.drawString(50, y, f"Passenger Name: {booking.name}")
    
    y -= 20
    p.drawString(50, y, f"Email: {booking.email}")
    
    y -= 30
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, "Journey Details:")
    
    y -= 25
    p.setFont("Helvetica", 11)
    p.drawString(50, y, f"Launch: {booking.route.launch_name}")
    
    y -= 20
    p.drawString(50, y, f"Route: {booking.route.origin} → {booking.route.destination}")
    
    y -= 20
    p.drawString(50, y, f"Departure: {booking.route.departure_time.strftime('%B %d, %Y at %I:%M %p')}")
    
    y -= 30
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, "Seat Information:")
    
    y -= 25
    p.setFont("Helvetica", 11)
    seat_class_display = booking.seat_class.replace('_', ' ').title()
    p.drawString(50, y, f"Class: {seat_class_display}")
    
    y -= 20
    p.drawString(50, y, f"Seat Numbers: {booking.seat_numbers}")
    
    y -= 20
    p.drawString(50, y, f"Number of Seats: {booking.seats_reserved}")
    
    y -= 30
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, "Payment Information:")
    
    y -= 25
    p.setFont("Helvetica", 11)
    p.drawString(50, y, f"Total Amount: ৳{booking.total_price}")
    
    y -= 20
    p.drawString(50, y, f"Status: {booking.status.upper()}")
    
    y -= 20
    p.drawString(50, y, f"Booking Date: {booking.booking_date.strftime('%B %d, %Y at %I:%M %p')}")
    
    # Footer
    p.line(50, 100, width - 50, 100)
    p.setFont("Helvetica-Oblique", 9)
    p.drawCentredString(width / 2, 80, "Thank you for choosing Book It Now!")
    p.drawCentredString(width / 2, 65, "Please arrive at the terminal 30 minutes before departure.")
    p.drawCentredString(width / 2, 50, "For support, contact us at support@bookitnow.com")
    
    # Close the PDF object cleanly
    p.showPage()
    p.save()
    
    # Get the value of the BytesIO buffer and write it to the response
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="launch_ticket_{booking.id}.pdf"'
    
    return response
