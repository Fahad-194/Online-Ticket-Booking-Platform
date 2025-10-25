from django.shortcuts import render, get_object_or_404,redirect
from django.http import JsonResponse
from .models import TrainRoute,Booking
from django.contrib.auth.decorators import login_required
from django.contrib import messages

@login_required
def train_home(request):
    routes = TrainRoute.objects.all()
    
    # Get search parameters
    origin = request.GET.get('origin', '')
    destination = request.GET.get('destination', '')
    departure_date = request.GET.get('departure_date', '')
    
    # Get filter parameters
    seat_classes = request.GET.getlist('seat_class')
    departure_time = request.GET.get('departure_time', '')
    
    # Apply search filters
    if origin:
        routes = routes.filter(origin__icontains=origin)
    if destination:
        routes = routes.filter(destination__icontains=destination)
    if departure_date:
        from datetime import datetime
        try:
            date_obj = datetime.strptime(departure_date, '%Y-%m-%d').date()
            routes = routes.filter(departure_time__date__gte=date_obj)
        except ValueError:
            pass
    
    # Apply seat class filter (check if any seat class has available seats)
    if seat_classes:
        from django.db.models import Q
        seat_filter = Q()
        for seat_class in seat_classes:
            if seat_class == 'ac':
                seat_filter |= Q(ac_seats__gt=0)
            elif seat_class == 'first_class':
                seat_filter |= Q(first_class_seats__gt=0)
            elif seat_class == 'shovan_chair':
                seat_filter |= Q(shovan_chair_seats__gt=0)
            elif seat_class == 'shovan':
                seat_filter |= Q(shovan_seats__gt=0)
            elif seat_class == 'shulov':
                seat_filter |= Q(shulov_seats__gt=0)
        routes = routes.filter(seat_filter)
    
    # Apply departure time filter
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
    
    # Prepare current filters for template
    current_filters = {
        'origin': origin,
        'destination': destination,
        'departure_date': departure_date,
        'seat_classes_filter': seat_classes,
        'departure_time_filter': departure_time,
    }
    
    return render(request, 'Train/Train_Home.html', {
        'routes': routes,
        'current_filters': current_filters,
    })


def get_seat_info(request, route_id, seat_class):
    try:
        route = TrainRoute.objects.get(id=route_id)

        if seat_class == 'ac':
            available_seats = route.ac_seats
            price = route.ac_price
        elif seat_class == 'first_class':
            available_seats = route.first_class_seats
            price = route.first_class_price
        elif seat_class == 'shovan_chair':
            available_seats = route.shovan_chair_seats
            price = route.shovan_chair_price
        elif seat_class == 'shovan':
            available_seats = route.shovan_seats
            price = route.shovan_price
        elif seat_class == 'shulov':
            available_seats = route.shulov_seats
            price = route.shulov_price
        else:
            available_seats = 0
            price = 0

        return JsonResponse({
            'available_seats': available_seats,
            'price': price
        })
    except TrainRoute.DoesNotExist:
        return JsonResponse({'error': 'Route not found'}, status=404)


def book_train_ticket(request, route_id):
    route = get_object_or_404(TrainRoute, id=route_id)

    # Get seat class from query parameters or default to 'ac'
    seat_class = request.GET.get('seat_class', 'ac')

    # Fetch seat info based on the seat class (available seats and price)
    seat_info = {
        'ac': (route.ac_available_seats, route.ac_price, route.ac_seats),
        'first_class': (route.first_class_available_seats, route.first_class_price, route.first_class_seats),
        'shovan_chair': (route.shovan_chair_available_seats, route.shovan_chair_price, route.shovan_chair_seats),
        'shovan': (route.shovan_available_seats, route.shovan_price, route.shovan_seats),
        'shulov': (route.shulov_available_seats, route.shulov_price, route.shulov_seats),
    }
    available_seats, price, total_seats = seat_info.get(seat_class, (0, 0, 0))

    if request.method == "POST":
        name = request.POST['name']
        email = request.POST['email']
        seat_class = request.POST['seat_class']
        selected_seats = request.POST.get('selected_seats', '')
        boggie = request.POST.get('boggie', '')
        
        # Count seats from selected_seats string
        if selected_seats:
            seat_list = selected_seats.split(',')
            seats_booked = len(seat_list)
        else:
            messages.error(request, "Please select at least one seat.")
            return redirect('book_train_ticket', route_id=route_id)

        # Check if user already has a reserved or paid booking for these seats
        existing_bookings = Booking.objects.filter(
            email=email,
            route=route,
            seat_class=seat_class,
            status__in=['reserved', 'paid']
        )
        
        for existing_booking in existing_bookings:
            if existing_booking.seat_numbers:
                existing_seats = set(existing_booking.seat_numbers.split(','))
                new_seats = set(seat_list)
                if existing_seats & new_seats:  # If there's any overlap
                    messages.error(request, "You already have a reservation for some of these seats. Please check your booking history.")
                    return redirect('booking_history')

        if seats_booked > available_seats:
            messages.error(request, "Not enough seats available.")
            return redirect('book_train_ticket', route_id=route_id)

        total_price = price * seats_booked

        # Create a new booking with 'reserved' status
        booking = Booking.objects.create(
            name=name,
            email=email,
            route=route,
            seat_class=seat_class,
            seats_reserved=seats_booked,
            seat_numbers=selected_seats,
            boggie=boggie,
            total_price=total_price,
            status='reserved'  # Temporarily reserve seats
        )

        # DON'T decrease seats - race condition (first to pay wins)

        # Redirect to confirmation page first
        messages.success(request, "Seats reserved! Please review your booking.")
        return redirect('train_ticket_confirmation', booking_id=booking.id)

    # Calculate total train capacity (all seat types)
    total_train_seats = (
        route.ac_seats + 
        route.first_class_seats + 
        route.shovan_chair_seats + 
        route.shovan_seats + 
        route.shulov_seats
    )
    
    # Get ONLY paid seats to show as booked (gray)
    # Reserved seats should remain available (blue) for other users
    bookings = Booking.objects.filter(
        route=route, 
        seat_class=seat_class, 
        status='paid'  # Only show PAID seats as booked
    )
    booked_seats = []
    for booking in bookings:
        if booking.seat_numbers:
            booked_seats.extend(booking.seat_numbers.split(','))
    
    # Use the total_seats we already fetched (original capacity for this seat class)
    total_capacity = total_seats
    
    import json
    context = {
        'route': route,
        'seat_class': seat_class,
        'available_seats': available_seats,
        'total_capacity': total_capacity,
        'price': price,
        'total_train_seats': total_train_seats,
        'booked_seats_json': json.dumps(booked_seats),
    }
    return render(request, 'train/book_train_ticket.html', context)


from django.shortcuts import render, get_object_or_404
from django.contrib import messages
from .models import Booking


def train_payment_page(request, booking_id):
    """Handle the payment page for train tickets."""

    # Retrieve the booking object by booking_id
    booking = get_object_or_404(Booking, id=booking_id)

    if request.method == 'POST':
        # Check if seats are still available (not already paid by someone else)
        seat_list = booking.seat_numbers.split(',')
        
        # Get all paid bookings for this route and seat class
        paid_bookings = Booking.objects.filter(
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
            
            # Cancel this booking (NO need to restore seats - they were never decreased!)
            booking.status = 'canceled'
            booking.save()
            
            return redirect('book_train_ticket', route_id=booking.route.id)
        
        # Seats are still available - proceed with payment
        booking.status = 'paid'  # Update status to 'paid'
        booking.save()
        
        # NOW decrease seats (only when payment is successful)
        route = booking.route
        seat_class_field = f"{booking.seat_class}_seats"
        available_seats = getattr(route, seat_class_field)
        setattr(route, seat_class_field, available_seats - booking.seats_reserved)
        route.save()

        # Send a success message to the user
        messages.success(request, "Payment successful! Your booking is confirmed.")

        # Redirect to a payment success page or booking confirmation page
        return render(request, 'Bus/payment_success.html', {'booking': booking})

    # Render the payment page for the user to view their booking details
    return render(request, 'Train/payment.html', {'booking': booking})


def train_ticket_confirmation(request, booking_id):
    """Show train ticket confirmation details for a specific booking."""
    booking = get_object_or_404(Booking, id=booking_id)
    context = {
        'booking': booking,
    }
    return render(request, 'Train/ticket_confirmation.html', context)


def search_train(request):
    query = request.GET.get('query', '')  # Get search query from the request
    routes = TrainRoute.objects.filter(destination__icontains=query)  # Filter routes based on the query
    return render(request, 'train/search_train.html', {'routes': routes, 'query': query})


def reserve_ticket(request, route_id):
    # Retrieve the route object
    route = get_object_or_404(TrainRoute, id=route_id)

    # Get the seat class from the GET parameters or fallback to default 'ac'
    seat_class = request.GET.get('seat_class', 'ac')

    # Define available seat and price info based on seat class
    seat_info = {
        'ac': (route.ac_seats, route.ac_price),
        'first_class': (route.first_class_seats, route.first_class_price),
        'shovan_chair': (route.shovan_chair_seats, route.shovan_chair_price),
        'shovan': (route.shovan_seats, route.shovan_price),
        'shulov': (route.shulov_seats, route.shulov_price),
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
            return redirect('book_train_ticket', route_id=route_id)

        # Calculate the total price
        total_price = price * seats_booked

        # Create a new booking record in the database
        booking = Booking.objects.create(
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
        return render(request, 'train/ticket_confirmation.html', {
            'name': name,
            'email': email,
            'route': route,
            'seat_class': seat_class,
            'seats': seats_booked,
            'total_price': total_price,
        })

    # If the request method is not POST (maybe an error or invalid access), redirect back to booking page
    return redirect('book_train_ticket', route_id=route_id)

# Example view
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .models import TrainRoute, Booking
from django.contrib import messages
import json
from .pdf_utils import generate_train_ticket_pdf

def cancel_train_ticket(request, booking_id):
    """Cancel a train ticket and update seat availability."""

    # Get the booking object by ID
    booking = get_object_or_404(Booking, id=booking_id)

    # Allow cancellation for 'reserved' and 'paid' tickets
    if booking.status == 'canceled':
        messages.error(request, "This ticket is already canceled.")
        return redirect('Train_Home')

    # Get the associated route to update available seats
    route = booking.route

    # Only restore seats if booking was PAID (seats were decreased)
    if booking.status == 'paid':
        seat_class_field = f"{booking.seat_class}_seats"
        available_seats = getattr(route, seat_class_field)
        setattr(route, seat_class_field, available_seats + booking.seats_reserved)
        route.save()
    # If status is 'reserved', seats were never decreased

    # Update booking status to 'canceled'
    booking.status = 'canceled'
    booking.save()

    # Display success message and redirect to booking history page or confirmation page
    messages.success(request, "Your ticket has been successfully canceled.")
    return render(request, 'Train/cancel_ticket.html', {'booking': booking})


@login_required
def download_train_ticket_pdf(request, booking_id):
    """Download train ticket as PDF"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Only allow PDF download for paid tickets
    if booking.status != 'paid':
        messages.error(request, "PDF download is only available for paid tickets.")
        return redirect('booking_history')
    
    # Generate PDF
    pdf_buffer = generate_train_ticket_pdf(booking)
    
    # Create HTTP response with PDF
    response = HttpResponse(pdf_buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="train_ticket_{booking.id}.pdf"'
    
    return response


