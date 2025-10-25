from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from .models import BusRoute, Booking, BusOperator
from django.contrib import messages
from fuzzywuzzy import fuzz
from django.conf import settings
import stripe
from django.db.models import Q
from datetime import datetime
from .pdf_utils import generate_bus_ticket_pdf

stripe.api_key = settings.STRIPE_SECRET_KEY


@login_required
def bus_home(request):
    routes = BusRoute.objects.all()

    # Get filter parameters
    origin = request.GET.get('origin', '')
    destination = request.GET.get('destination', '')
    departure_date = request.GET.get('departure_date', '')
    departure_time_filter = request.GET.get('departure_time', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    sort_by = request.GET.get('sort_by', 'departure_time')

    # NEW: Get operator and bus type filters
    operators_filter = request.GET.getlist('operator')
    bus_types_filter = request.GET.getlist('bus_type')

    # Apply filters
    if origin:
        routes = routes.filter(origin__icontains=origin)

    if destination:
        routes = routes.filter(destination__icontains=destination)

    if departure_date:
        try:
            date_obj = datetime.strptime(departure_date, '%Y-%m-%d').date()
            routes = routes.filter(departure_time__date__gte=date_obj)
        except ValueError:
            pass

    if min_price:
        try:
            routes = routes.filter(price__gte=float(min_price))
        except ValueError:
            pass

    if max_price:
        try:
            routes = routes.filter(price__lte=float(max_price))
        except ValueError:
            pass

    # Apply departure time filter
    if departure_time_filter:
        if departure_time_filter == 'morning':
            routes = routes.filter(departure_time__hour__gte=6, departure_time__hour__lt=12)
        elif departure_time_filter == 'afternoon':
            routes = routes.filter(departure_time__hour__gte=12, departure_time__hour__lt=18)
        elif departure_time_filter == 'evening':
            routes = routes.filter(departure_time__hour__gte=18, departure_time__hour__lt=24)
        elif departure_time_filter == 'night':
            routes = routes.filter(Q(departure_time__hour__gte=0, departure_time__hour__lt=6))

    # NEW: Apply operator filter
    if operators_filter:
        routes = routes.filter(operator__id__in=operators_filter)

    # NEW: Apply bus type filter
    if bus_types_filter:
        routes = routes.filter(bus_type__in=bus_types_filter)

    # Apply sorting
    if sort_by == 'price_low':
        routes = routes.order_by('price')
    elif sort_by == 'price_high':
        routes = routes.order_by('-price')
    else:
        routes = routes.order_by('departure_time')

    # Get all operators for filter options
    all_operators = BusOperator.objects.all()

    context = {
        'routes': routes,
        'all_operators': all_operators,
        'current_filters': {
            'origin': origin,
            'destination': destination,
            'departure_date': departure_date,
            'departure_time_filter': departure_time_filter,
            'min_price': min_price,
            'max_price': max_price,
            'sort_by': sort_by,
            'operators_filter': operators_filter,
            'bus_types_filter': bus_types_filter,
        }
    }

    return render(request, 'Bus/Bus_Home.html', context)


def book_ticket(request, route_id):
    """Display seat selection page"""
    route = get_object_or_404(BusRoute, id=route_id)

    # Get only PAID seats (not reserved) - reserved seats remain available
    booked_seats = Booking.objects.filter(
        route=route,
        status='paid'
    ).values_list('seat_numbers', flat=True)

    # Flatten the list of seat numbers
    booked_seat_list = []
    for seats in booked_seats:
        if seats:
            booked_seat_list.extend(seats.split(','))

    if request.method == "POST":
        name = request.POST.get('name')
        email = request.POST.get('email')
        selected_seats = request.POST.get('selected_seats', '')

        if not selected_seats:
            messages.error(request, "Please select at least one seat.")
            return redirect('book_ticket', route_id=route_id)

        seat_list = selected_seats.split(',')
        seats_count = len(seat_list)

        # Check if user already has a reserved or paid booking for these seats
        existing_bookings = Booking.objects.filter(
            customer_email=email,
            route=route,
            status__in=['reserved', 'paid']
        )
        
        for existing_booking in existing_bookings:
            if existing_booking.seat_numbers:
                existing_seats = set(existing_booking.seat_numbers.split(','))
                new_seats = set(seat_list)
                if existing_seats & new_seats:  # If there's any overlap
                    messages.error(request, "You already have a reservation for some of these seats. Please check your booking history.")
                    return redirect('booking_history')

        # Check if there are enough available seats
        if seats_count > route.available_seats:
            messages.error(request, "Not enough seats available.")
            return redirect('book_ticket', route_id=route_id)

        # Calculate the total price
        total_price = route.price * seats_count

        # Create the booking
        booking = Booking.objects.create(
            customer_name=name,
            customer_email=email,
            route=route,
            seats=seats_count,
            seat_numbers=selected_seats,
            total_price=total_price,
            status='reserved'
        )

        # DON'T decrease seats - allow race condition (first to PAY wins)

        # Redirect to confirmation page first
        messages.success(request, "Seats reserved! Please review your booking.")
        return redirect('ticket_confirmation', booking_id=booking.id)

    context = {
        'route': route,
        'booked_seats': booked_seat_list,
        'total_seats': route.total_seats,
    }
    return render(request, 'Bus/book_ticket.html', context)


def ticket_confirmation(request, booking_id):
    """Show ticket confirmation details for a specific booking."""
    booking = get_object_or_404(Booking, id=booking_id)
    total_price = booking.route.price * booking.seats
    context = {
        'booking': booking,
        'name': request.user,
        'total_price': total_price,
        'email': booking.customer_email,
        'route': booking.route,
    }
    return render(request, 'Bus/ticket_confirmation.html', context)


def payment_page(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)

    if request.method == 'POST':
        # Check if seats are still available (race condition check)
        seat_list = booking.seat_numbers.split(',')
        
        # Get all paid bookings for this route
        paid_bookings = Booking.objects.filter(
            route=booking.route,
            status='paid'
        ).exclude(id=booking.id)
        
        # Get all paid seat numbers
        paid_seats = []
        for paid_booking in paid_bookings:
            if paid_booking.seat_numbers:
                paid_seats.extend(paid_booking.seat_numbers.split(','))
        
        # Check if any reserved seats are already paid
        conflicting_seats = [seat for seat in seat_list if seat in paid_seats]
        
        if conflicting_seats:
            # Someone else paid first!
            messages.error(request, f"Sorry! Seats {', '.join(conflicting_seats)} were already booked by another user. Please select different seats.")
            booking.status = 'canceled'
            booking.save()
            return redirect('book_ticket', route_id=booking.route.id)
        
        # Seats available - decrease NOW and mark as paid
        route = booking.route
        route.available_seats -= booking.seats
        route.save()
        
        booking.status = 'paid'
        booking.save()
        messages.success(request, "Payment successful! Your booking is confirmed.")
        return render(request, 'Bus/payment_successful.html', {'booking': booking})

    return render(request, 'Bus/payment.html', {'booking': booking})


def pay_card(request, booking_id):
    # Check if it's a train, bus, air, or launch booking from URL parameter
    from bus.models import Booking as BusBooking
    from train.models import Booking as TrainBooking
    from air.models import AirBooking
    from launch.models import LaunchBooking
    
    booking_type = request.GET.get('type', 'bus')  # Default to bus for backward compatibility
    
    if booking_type == 'train':
        booking = get_object_or_404(TrainBooking, id=booking_id)
        total_price = booking.total_price
    elif booking_type == 'air':
        booking = get_object_or_404(AirBooking, id=booking_id)
        total_price = booking.total_price
    elif booking_type == 'launch':
        booking = get_object_or_404(LaunchBooking, id=booking_id)
        total_price = booking.total_price
    else:
        booking = get_object_or_404(BusBooking, id=booking_id)
        total_price = booking.route.price * booking.seats
    
    return render(request, 'Bus/pay_card.html', {
        'booking': booking, 
        'total_price': total_price,
        'booking_type': booking_type
    })


def process_card_payment(request, booking_id):
    # Check booking type from URL parameter
    from bus.models import Booking as BusBooking
    from train.models import Booking as TrainBooking
    from air.models import AirBooking
    from launch.models import LaunchBooking
    
    booking_type = request.GET.get('type', 'bus')
    
    if booking_type == 'train':
        booking = get_object_or_404(TrainBooking, id=booking_id)
        total_price = booking.total_price
    elif booking_type == 'air':
        booking = get_object_or_404(AirBooking, id=booking_id)
        total_price = booking.total_price
    elif booking_type == 'launch':
        booking = get_object_or_404(LaunchBooking, id=booking_id)
        total_price = booking.total_price
    else:
        booking = get_object_or_404(BusBooking.objects.select_related('route', 'route__operator'), id=booking_id)
        total_price = booking.route.price * booking.seats

    if request.method == "POST":
        name = request.POST.get('name')
        card_number = request.POST.get('card_number')

        if not name or not card_number:
            messages.error(request, "All fields are required.")
            return render(request, 'Bus/pay_card.html', {'booking': booking})

        if len(card_number) != 16 or not card_number.isdigit():
            messages.error(request, "Invalid card number.")
            return render(request, 'Bus/pay_card.html', {'booking': booking})

        try:
            # Check if seats are still available (race condition check)
            seat_list = booking.seat_numbers.split(',')
            
            # Get all paid bookings for this route
            if booking_type == 'train':
                from train.models import Booking as TrainBooking
                paid_bookings = TrainBooking.objects.filter(
                    route=booking.route,
                    seat_class=booking.seat_class,
                    status='paid'
                ).exclude(id=booking.id)
            elif booking_type == 'air':
                paid_bookings = AirBooking.objects.filter(
                    route=booking.route,
                    seat_class=booking.seat_class,
                    status='paid'
                ).exclude(id=booking.id)
            elif booking_type == 'launch':
                paid_bookings = LaunchBooking.objects.filter(
                    route=booking.route,
                    seat_class=booking.seat_class,
                    status='paid'
                ).exclude(id=booking.id)
            else:
                paid_bookings = BusBooking.objects.filter(
                    route=booking.route,
                    status='paid'
                ).exclude(id=booking.id)
            
            # Get all paid seat numbers
            paid_seats = []
            for paid_booking in paid_bookings:
                if paid_booking.seat_numbers:
                    paid_seats.extend(paid_booking.seat_numbers.split(','))
            
            # Check if any reserved seats are already paid
            conflicting_seats = [seat for seat in seat_list if seat in paid_seats]
            
            if conflicting_seats:
                # Someone else paid first!
                messages.error(request, f"Sorry! Seats {', '.join(conflicting_seats)} were already booked by another user.")
                booking.status = 'canceled'
                booking.save()
                if booking_type == 'train':
                    return redirect('book_train_ticket', route_id=booking.route.id)
                elif booking_type == 'air':
                    return redirect('book_air_ticket', route_id=booking.route.id)
                elif booking_type == 'launch':
                    return redirect('book_launch_ticket', route_id=booking.route.id)
                else:
                    return redirect('book_ticket', route_id=booking.route.id)
            
            # Decrease seats NOW (after payment) - Air doesn't decrease, uses count
            route = booking.route
            if booking_type == 'train':
                seat_class_field = f"{booking.seat_class}_seats"
                available_seats = getattr(route, seat_class_field)
                setattr(route, seat_class_field, available_seats - booking.seats_reserved)
                route.save()
            elif booking_type == 'air':
                # Air doesn't decrease route seats, availability is calculated dynamically
                pass
            elif booking_type == 'launch':
                # Mark launch seats as booked
                if booking.seat_class == 'single_cabin':
                    route.mark_single_cabin_booked(seat_list)
                elif booking.seat_class == 'double_cabin':
                    route.mark_double_cabin_booked(seat_list)
                elif booking.seat_class == 'ac_chair':
                    route.mark_ac_seat_booked(seat_list)
                elif booking.seat_class == 'normal_chair':
                    route.mark_normal_seat_booked(seat_list)
            else:
                route.available_seats -= booking.seats
                route.save()
            
            booking.status = 'paid'
            if booking_type == 'bus':
                booking.payment_status = 'paid'
            booking.save()
            
            # Reload booking with related data
            if booking_type == 'train':
                booking_refreshed = TrainBooking.objects.select_related('route').get(id=booking_id)
            elif booking_type == 'air':
                booking_refreshed = AirBooking.objects.select_related('route').get(id=booking_id)
            elif booking_type == 'launch':
                booking_refreshed = LaunchBooking.objects.select_related('route').get(id=booking_id)
            else:
                booking_refreshed = BusBooking.objects.select_related('route', 'route__operator').get(id=booking_id)

            context = {
                'user_name': name,
                'amount': total_price,
                'booking': booking_refreshed,
                'booking_type': booking_type
            }
            
            return render(request, 'Bus/payment_success.html', context)
        except Exception as e:
            print(f"Payment Error: {str(e)}")
            import traceback
            traceback.print_exc()
            messages.error(request, f"Payment failed: {str(e)}")
            return render(request, 'Bus/payment_failed.html', {'error': str(e)})

    return render(request, 'Bus/pay_card.html', {'booking': booking})


def cancel_ticket(request, booking_id):
    """Cancel a ticket and update seat availability."""
    booking = get_object_or_404(Booking, id=booking_id)

    if booking.status == 'paid':
        messages.error(request, "You cannot cancel a paid ticket.")
        return redirect('booking_history')

    route = booking.route
    route.available_seats += booking.seats
    route.save()

    booking.status = 'canceled'
    booking.save()

    messages.success(request, "Your ticket has been successfully canceled.")
    return render(request, 'Bus/cancel_ticket.html', {'booking': booking})


@login_required
def booking_history(request):
    from train.models import Booking as TrainBooking
    from launch.models import LaunchBooking
    from air.models import AirBooking
    
    # Get bus bookings
    bus_bookings = Booking.objects.filter(customer_email=request.user.email).select_related('route', 'route__operator').order_by('-booking_date')
    for booking in bus_bookings:
        booking.transport_type = 'Bus'
        booking.icon = '🚌'
        if not booking.total_price:
            booking.total_price = booking.route.price * booking.seats
        
        # Check if reserved seats are already booked by others
        booking.seats_taken_by_others = False
        if booking.status == 'reserved' and booking.seat_numbers:
            seat_list = booking.seat_numbers.split(',')
            paid_bookings = Booking.objects.filter(
                route=booking.route,
                status='paid'
            ).exclude(id=booking.id)
            
            paid_seats = []
            for paid_booking in paid_bookings:
                if paid_booking.seat_numbers:
                    paid_seats.extend(paid_booking.seat_numbers.split(','))
            
            conflicting_seats = [seat for seat in seat_list if seat in paid_seats]
            if conflicting_seats:
                booking.seats_taken_by_others = True
                booking.conflicting_seats = ', '.join(conflicting_seats)
    
    # Get train bookings
    train_bookings = TrainBooking.objects.filter(email=request.user.email).select_related('route').order_by('-id')
    for booking in train_bookings:
        booking.transport_type = 'Train'
        booking.icon = '🚂'
        booking.customer_email = booking.email
        
        # Check if reserved seats are already booked by others
        booking.seats_taken_by_others = False
        if booking.status == 'reserved' and booking.seat_numbers:
            seat_list = booking.seat_numbers.split(',')
            paid_bookings = TrainBooking.objects.filter(
                route=booking.route,
                seat_class=booking.seat_class,
                status='paid'
            ).exclude(id=booking.id)
            
            paid_seats = []
            for paid_booking in paid_bookings:
                if paid_booking.seat_numbers:
                    paid_seats.extend(paid_booking.seat_numbers.split(','))
            
            conflicting_seats = [seat for seat in seat_list if seat in paid_seats]
            if conflicting_seats:
                booking.seats_taken_by_others = True
                booking.conflicting_seats = ', '.join(conflicting_seats)
    
    # Get launch bookings
    launch_bookings = LaunchBooking.objects.filter(email=request.user.email).select_related('route').order_by('-id')
    for booking in launch_bookings:
        booking.transport_type = 'Launch'
        booking.icon = '🚢'
        booking.customer_email = booking.email
        
        # Check if reserved seats are already booked by others
        booking.seats_taken_by_others = False
        if booking.status == 'reserved' and booking.seat_numbers:
            seat_list = booking.seat_numbers.split(',')
            paid_bookings = LaunchBooking.objects.filter(
                route=booking.route,
                seat_class=booking.seat_class,
                status='paid'
            ).exclude(id=booking.id)
            
            paid_seats = []
            for paid_booking in paid_bookings:
                if paid_booking.seat_numbers:
                    paid_seats.extend(paid_booking.seat_numbers.split(','))
            
            conflicting_seats = [seat for seat in seat_list if seat in paid_seats]
            if conflicting_seats:
                booking.seats_taken_by_others = True
                booking.conflicting_seats = ', '.join(conflicting_seats)
    
    # Get air bookings
    air_bookings = AirBooking.objects.filter(email=request.user.email).select_related('route').order_by('-id')
    for booking in air_bookings:
        booking.transport_type = 'Air'
        booking.icon = '✈️'
        booking.customer_email = booking.email
        
        # Check if reserved seats are already booked by others
        booking.seats_taken_by_others = False
        if booking.status == 'reserved' and booking.seat_numbers:
            seat_list = booking.seat_numbers.split(',')
            paid_bookings = AirBooking.objects.filter(
                route=booking.route,
                seat_class=booking.seat_class,
                status='paid'
            ).exclude(id=booking.id)
            
            paid_seats = []
            for paid_booking in paid_bookings:
                if paid_booking.seat_numbers:
                    paid_seats.extend(paid_booking.seat_numbers.split(','))
            
            conflicting_seats = [seat for seat in seat_list if seat in paid_seats]
            if conflicting_seats:
                booking.seats_taken_by_others = True
                booking.conflicting_seats = ', '.join(conflicting_seats)
    
    # Combine all bookings
    all_bookings = {
        'bus': list(bus_bookings),
        'train': list(train_bookings),
        'launch': list(launch_bookings),
        'air': list(air_bookings)
    }
    
    return render(request, 'Bus/booking_history.html', {'all_bookings': all_bookings})


def search_bus(request):
    query = request.GET.get('query', '').strip()
    routes = BusRoute.objects.all()

    if query:
        matched_routes = []
        for route in routes:
            destination_match = fuzz.partial_ratio(query.lower(), route.destination.lower())
            origin_match = fuzz.partial_ratio(query.lower(), route.origin.lower())
            if destination_match >= 70 or origin_match >= 70:
                matched_routes.append(route)

        return render(request, 'Bus/search_bus.html', {'routes': matched_routes, 'query': query})

    return render(request, 'Bus/search_bus.html', {'routes': routes, 'query': query})


@login_required
def download_bus_ticket_pdf(request, booking_id):
    """Download bus ticket as PDF"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Only allow PDF download for paid tickets
    if booking.status != 'paid':
        messages.error(request, "PDF download is only available for paid tickets.")
        return redirect('booking_history')
    
    # Generate PDF
    pdf_buffer = generate_bus_ticket_pdf(booking)
    
    # Create HTTP response with PDF
    response = HttpResponse(pdf_buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="bus_ticket_{booking.id}.pdf"'
    
    return response