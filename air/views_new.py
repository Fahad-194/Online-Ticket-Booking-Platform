from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from .models import AirRoute, AirBooking
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models


@login_required
def air_home(request):
    """Display all available air routes"""
    routes = AirRoute.objects.all()
    return render(request, 'air/air_Home.html', {'routes': routes})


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
