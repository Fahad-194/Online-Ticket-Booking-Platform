from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from bus.models import Booking as BusBooking
from train.models import Booking as TrainBooking
from launch.models import LaunchBooking

def pay_bkash(request, booking_id):
    # Check if it's a train, bus, air, or launch booking from URL parameter
    from air.models import AirBooking
    
    booking_type = request.GET.get('type', 'bus')  # Default to bus
    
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

    # Pass the booking and total_price to the template
    return render(request, 'payment/pay_bkash.html', {'booking': booking, 'total_price': total_price, 'booking_type': booking_type})


def bkash_payment_process(request, booking_id):
    # Check booking type from URL parameter
    from air.models import AirBooking
    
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
        booking = get_object_or_404(BusBooking, id=booking_id)
        total_price = booking.route.price * booking.seats

    if request.method == "POST":
        name = request.POST.get('name')
        amount = total_price
        phone_number = request.POST.get('phone_number')

        # Basic validation checks
        if not name or not phone_number:
            messages.error(request, "All fields are required.")
            return render(request, 'payment/pay_bkash.html', {'booking': booking, 'total_price': total_price})

        # Validate phone number (simple check for 11 digits)
        if len(phone_number) != 11 or not phone_number.isdigit():
            messages.error(request, "Invalid phone number. Please enter a valid 11-digit bKash number.")
            return render(request, 'payment/pay_bkash.html', {'booking': booking, 'total_price': total_price})

        try:
            if int(amount) <= 0:
                raise ValueError("Amount should be greater than zero.")

            # Decrease seats NOW (after payment)
            route = booking.route
            if booking_type == 'bus':
                route.available_seats -= booking.seats
                route.save()
            elif booking_type == 'train':
                seat_class_field = f"{booking.seat_class}_seats"
                available_seats = getattr(route, seat_class_field)
                setattr(route, seat_class_field, available_seats - booking.seats_reserved)
                route.save()
            elif booking_type == 'launch':
                seat_list = booking.seat_numbers.split(',')
                if booking.seat_class == 'single_cabin':
                    route.mark_single_cabin_booked(seat_list)
                elif booking.seat_class == 'double_cabin':
                    route.mark_double_cabin_booked(seat_list)
                elif booking.seat_class == 'ac_chair':
                    route.mark_ac_seat_booked(seat_list)
                elif booking.seat_class == 'normal_chair':
                    route.mark_normal_seat_booked(seat_list)

            # Update booking status to 'paid'
            booking.status = 'paid'
            if booking_type == 'bus':
                booking.payment_status = 'paid'
            booking.save()
            
            # Reload booking with related data
            if booking_type == 'bus':
                booking_refreshed = BusBooking.objects.select_related('route', 'route__operator').get(id=booking_id)
            elif booking_type == 'train':
                booking_refreshed = TrainBooking.objects.select_related('route').get(id=booking_id)
            elif booking_type == 'launch':
                booking_refreshed = LaunchBooking.objects.select_related('route').get(id=booking_id)
            else:
                from air.models import AirBooking
                booking_refreshed = AirBooking.objects.select_related('route').get(id=booking_id)

            return render(request, 'Bus/payment_success.html', {
                'user_name': name,
                'amount': amount,
                'booking': booking_refreshed,
                'booking_type': booking_type
            })

        except Exception as e:
            messages.error(request, f"Payment failed: {str(e)}")
            return render(request, 'Bus/payment_failed.html', {'error': str(e)})

    return render(request, 'payment/pay_bkash.html', {'booking': booking, 'total_price': total_price})


def pay_rocket(request, booking_id):
    # Check if it's a train, bus, air, or launch booking from URL parameter
    from air.models import AirBooking
    
    booking_type = request.GET.get('type', 'bus')  # Default to bus
    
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

    # Pass the booking and total_price to the template
    return render(request, 'payment/pay_rocket.html', {'booking': booking, 'total_price': total_price, 'booking_type': booking_type})


def rocket_payment_process(request, booking_id):
    # Check booking type from URL parameter
    from air.models import AirBooking
    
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
        booking = get_object_or_404(BusBooking, id=booking_id)
        total_price = booking.route.price * booking.seats

    if request.method == "POST":
        name = request.POST.get('name')
        amount = total_price
        phone_number = request.POST.get('phone_number')

        # Basic validation checks
        if not name or not phone_number:
            messages.error(request, "All fields are required.")
            return render(request, 'payment/pay_rocket.html', {'booking': booking, 'total_price': total_price})

        # Validate phone number (simple check for 11 digits)
        if len(phone_number) != 11 or not phone_number.isdigit():
            messages.error(request, "Invalid phone number. Please enter a valid 11-digit Rocket number.")
            return render(request, 'payment/pay_rocket.html', {'booking': booking, 'total_price': total_price})

        try:
            if int(amount) <= 0:
                raise ValueError("Amount should be greater than zero.")

            # Decrease seats NOW (after payment)
            route = booking.route
            if booking_type == 'bus':
                route.available_seats -= booking.seats
                route.save()
            elif booking_type == 'train':
                seat_class_field = f"{booking.seat_class}_seats"
                available_seats = getattr(route, seat_class_field)
                setattr(route, seat_class_field, available_seats - booking.seats_reserved)
                route.save()
            elif booking_type == 'launch':
                seat_list = booking.seat_numbers.split(',')
                if booking.seat_class == 'single_cabin':
                    route.mark_single_cabin_booked(seat_list)
                elif booking.seat_class == 'double_cabin':
                    route.mark_double_cabin_booked(seat_list)
                elif booking.seat_class == 'ac_chair':
                    route.mark_ac_seat_booked(seat_list)
                elif booking.seat_class == 'normal_chair':
                    route.mark_normal_seat_booked(seat_list)

            # Update booking status to 'paid'
            booking.status = 'paid'
            if booking_type == 'bus':
                booking.payment_status = 'paid'
            booking.save()
            
            # Reload booking with related data
            if booking_type == 'bus':
                booking_refreshed = BusBooking.objects.select_related('route', 'route__operator').get(id=booking_id)
            elif booking_type == 'train':
                booking_refreshed = TrainBooking.objects.select_related('route').get(id=booking_id)
            elif booking_type == 'launch':
                booking_refreshed = LaunchBooking.objects.select_related('route').get(id=booking_id)
            else:
                from air.models import AirBooking
                booking_refreshed = AirBooking.objects.select_related('route').get(id=booking_id)

            return render(request, 'Bus/payment_success.html', {
                'user_name': name,
                'amount': amount,
                'booking': booking_refreshed,
                'booking_type': booking_type
            })

        except Exception as e:
            messages.error(request, f"Payment failed: {str(e)}")
            return render(request, 'Bus/payment_failed.html', {'error': str(e)})

    return render(request, 'payment/pay_rocket.html', {'booking': booking, 'total_price': total_price})
