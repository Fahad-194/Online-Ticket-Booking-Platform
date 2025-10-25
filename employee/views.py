from django.shortcuts import render, redirect,get_object_or_404
from django.contrib import messages
from .forms import EmployeeSignupForm
from django.contrib.auth import authenticate, login
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from django.template.loader import render_to_string
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from .forms import BusRoutesForm
from bus.models import BusRoute, BusOperator
from .forms import TrainRouteForm
from train.models import TrainRoute
from air.models import AirRoute
from .forms import AirRouteForm
from launch.models import LaunchRoute
from .forms import LaunchRouteForm
from .models import EmployeeActivity, Employee

def log_employee_activity(user, action, description=''):
    """Helper function to log employee activities"""
    try:
        # Try to get the employee instance
        employee = Employee.objects.get(id=user.id)
        EmployeeActivity.objects.create(
            employee=employee,
            action=action,
            description=description
        )
    except Exception as e:
        # Silently fail if logging doesn't work
        pass

def employee_signup_view(request):
    if request.method == 'POST':
        form = EmployeeSignupForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Admin account created successfully. You can now log in.')
            return redirect('employee_login')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = EmployeeSignupForm()

    return render(request, 'employee/employee_signup.html', {'form': form})

def employee_login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        employee_id = request.POST.get('employee_id')
        password = request.POST.get('password')

        # Retrieve the user by username and employee_id
        User = get_user_model()
        try:
            user = User.objects.get(username=username, employee_id=employee_id)
            # Check the password
            if user.check_password(password):
                if user.is_active:
                    login(request, user)  # Log the user in
                    messages.success(request, 'You have successfully logged in.')
                    return redirect('employee_dashboard')  # Redirect to an admin dashboard or main page
                else:
                    messages.error(request, 'Your account is inactive.')
            else:
                messages.error(request, 'Invalid username, employee ID, or password.')
        except User.DoesNotExist:
            messages.error(request, 'Invalid username, employee ID, or password.')

    return render(request, 'employee/employee_login.html')

def employee_dashboard(request):
    # Get statistics for dashboard
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    total_routes = (
        BusRoute.objects.count() + 
        TrainRoute.objects.count() + 
        AirRoute.objects.count() + 
        LaunchRoute.objects.count()
    )
    
    total_users = User.objects.filter(employee_id__isnull=True).count()
    
    total_bookings = (
        BusBooking.objects.count() + 
        TrainBooking.objects.count() + 
        AirBooking.objects.count() + 
        LaunchBooking.objects.count()
    )
    
    from prof.models import TravelExperience
    total_posts = TravelExperience.objects.count()
    
    context = {
        'total_routes': total_routes,
        'total_users': total_users,
        'total_bookings': total_bookings,
        'total_posts': total_posts,
    }
    
    return render(request, 'employee/employee_dashboard.html', context)
def bus_routes(request):
    from datetime import datetime
    from django.db.models import Q
    
    routes_b = BusRoute.objects.all()
    
    # Advanced search functionality - filter by multiple criteria
    origin = request.GET.get('origin', '')
    destination = request.GET.get('destination', '')
    bus_name = request.GET.get('bus_name', '')
    bus_number = request.GET.get('bus_number', '')
    journey_date = request.GET.get('journey_date', '')
    bus_type = request.GET.get('bus_type', '')
    
    # Apply filters
    if origin:
        routes_b = routes_b.filter(origin__icontains=origin)
    
    if destination:
        routes_b = routes_b.filter(destination__icontains=destination)
    
    if bus_name:
        routes_b = routes_b.filter(operator__name__icontains=bus_name)
    
    if bus_number:
        routes_b = routes_b.filter(bus_number__icontains=bus_number)
    
    if journey_date:
        # Filter by date (ignoring time)
        try:
            search_date = datetime.strptime(journey_date, '%Y-%m-%d').date()
            routes_b = routes_b.filter(departure_time__date=search_date)
        except ValueError:
            pass
    
    if bus_type:
        routes_b = routes_b.filter(bus_type=bus_type)
    
    context = {
        'routes': routes_b,
    }
    return render(request, 'employee/bus_routes.html', context)
def train_routes(request):
    routes_t = TrainRoute.objects.all()
    return render(request, 'employee/train_routes.html', {'routes': routes_t})
def air_routes(request):
    routes_a = AirRoute.objects.all()
    return render(request, 'employee/air_routes.html', {'routes': routes_a})
def launch_routes(request):
    routes_l = LaunchRoute.objects.all()
    return render(request, 'employee/launch_routes.html', {'routes': routes_l})

@login_required
def create_bus_routes(request):
    if request.method == 'POST':
        # Create a new BusRoute object manually from POST data
        try:
            from datetime import datetime
            
            # Debug: Print all POST data
            print("POST data:", request.POST)
            
            # Get or create bus operator
            bus_name = request.POST.get('bus_name')
            operator = None
            if bus_name:
                operator, created = BusOperator.objects.get_or_create(name=bus_name)
            
            # Parse datetime fields
            departure_date = request.POST.get('journey_date')  # Date from form (YYYY-MM-DD)
            departure_time_str = request.POST.get('departure_time')  # Time from form (HH:MM)
            arrival_time_str = request.POST.get('arrival_time')  # Time from form (HH:MM)
            
            print(f"Date: {departure_date}, Departure: {departure_time_str}, Arrival: {arrival_time_str}")
            
            # Combine date and time for departure
            departure_datetime = datetime.strptime(f"{departure_date} {departure_time_str}", "%Y-%m-%d %H:%M")
            
            # Combine date and time for arrival (if provided)
            arrival_datetime = None
            if arrival_time_str:
                arrival_datetime = datetime.strptime(f"{departure_date} {arrival_time_str}", "%Y-%m-%d %H:%M")
            
            # Get bus type - map form values to model choices
            bus_type_map = {
                'AC': 'AC',
                'Non-AC': 'NON_AC',
                'Sleeper': 'SLEEPER_AC',
                'Non-AC Sleeper': 'SLEEPER_NON_AC',
                'Semi Sleeper': 'SEMI_SLEEPER',
                'Luxury': 'LUXURY'
            }
            bus_type_input = request.POST.get('bus_type', 'Non-AC')
            bus_type = bus_type_map.get(bus_type_input, 'NON_AC')
            
            # Create the bus route
            bus_route = BusRoute.objects.create(
                origin=request.POST.get('from_location'),
                destination=request.POST.get('to_location'),
                departure_time=departure_datetime,
                arrival_time=arrival_datetime,
                total_seats=int(request.POST.get('total_seats', 40)),
                available_seats=int(request.POST.get('available_seats', 40)),
                price=float(request.POST.get('fare', 0)),
                bus_type=bus_type,
                bus_number=request.POST.get('bus_number'),
                operator=operator,
                amenities=''
            )
            
            print(f"Bus route created successfully: {bus_route}")
            messages.success(request, 'Bus route created successfully!')
            return redirect('bus_routes')
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error creating bus route: {error_details}")
            messages.error(request, f'Error creating bus route: {str(e)}')
    
    return render(request, 'employee/create_bus_routes.html')

@login_required
def update_bus_route(request, route_id):
    from datetime import datetime
    
    route = get_object_or_404(BusRoute, id=route_id)

    if request.method == 'POST':
        try:
            # Get or create bus operator
            bus_name = request.POST.get('bus_name')
            operator = None
            if bus_name:
                operator, created = BusOperator.objects.get_or_create(name=bus_name)
            
            # Parse datetime fields
            departure_date = request.POST.get('journey_date')
            departure_time_str = request.POST.get('departure_time')
            arrival_time_str = request.POST.get('arrival_time')
            
            # Combine date and time
            departure_datetime = datetime.strptime(f"{departure_date} {departure_time_str}", "%Y-%m-%d %H:%M")
            arrival_datetime = None
            if arrival_time_str:
                arrival_datetime = datetime.strptime(f"{departure_date} {arrival_time_str}", "%Y-%m-%d %H:%M")
            
            # Map bus type
            bus_type_map = {
                'AC': 'AC',
                'Non-AC': 'NON_AC',
                'Sleeper': 'SLEEPER_AC',
                'Non-AC Sleeper': 'SLEEPER_NON_AC',
                'Semi Sleeper': 'SEMI_SLEEPER',
                'Luxury': 'LUXURY'
            }
            bus_type_input = request.POST.get('bus_type', 'Non-AC')
            bus_type = bus_type_map.get(bus_type_input, 'NON_AC')
            
            # Update the route
            route.origin = request.POST.get('from_location')
            route.destination = request.POST.get('to_location')
            route.departure_time = departure_datetime
            route.arrival_time = arrival_datetime
            route.total_seats = int(request.POST.get('total_seats', 40))
            route.available_seats = int(request.POST.get('available_seats', 40))
            route.price = float(request.POST.get('fare', 0))
            route.bus_type = bus_type
            route.bus_number = request.POST.get('bus_number')
            route.operator = operator
            route.save()
            
            messages.success(request, 'Bus route updated successfully!')
            return redirect('bus_routes')
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error updating bus route: {error_details}")
            messages.error(request, f'Error updating bus route: {str(e)}')

    return render(request, 'employee/update_bus_route.html', {'route': route})

# Delete bus route view
@login_required
def delete_bus_route(request, route_id):
    route = get_object_or_404(BusRoute, id=route_id)

    if request.method == 'POST':
        route.delete()  # Delete the train route
        messages.success(request, 'Bus route deleted successfully.')
        return redirect('bus_routes')  # Redirect to the dashboard or a relevant page

    return render(request, 'employee/delete_bus_route.html', {'route': route})


@login_required
def create_train_routes(request):
    if request.method == 'POST':
        try:
            # Create train route from raw POST data
            train_route = TrainRoute.objects.create(
                train_name=request.POST.get('train_name'),
                train_number=request.POST.get('train_number'),
                origin=request.POST.get('from_location'),  # Template uses 'from_location'
                destination=request.POST.get('to_location'),  # Template uses 'to_location'
                departure_time=request.POST.get('departure_time'),
                arrival_time=request.POST.get('arrival_time'),
                
                # AC Class
                ac_seats=int(request.POST.get('ac_seats', 0)),
                ac_available_seats=int(request.POST.get('ac_seats', 0)),  # Initially all seats available
                ac_price=float(request.POST.get('ac_price', 0)),
                
                # First Class
                first_class_seats=int(request.POST.get('first_class_seats', 0)),
                first_class_available_seats=int(request.POST.get('first_class_seats', 0)),
                first_class_price=float(request.POST.get('first_class_price', 0)),
                
                # Shovan Chair
                shovan_chair_seats=int(request.POST.get('shovan_chair_seats', 0)),
                shovan_chair_available_seats=int(request.POST.get('shovan_chair_seats', 0)),
                shovan_chair_price=float(request.POST.get('shovan_chair_price', 0)),
                
                # Shovan
                shovan_seats=int(request.POST.get('shovan_seats', 0)),
                shovan_available_seats=int(request.POST.get('shovan_seats', 0)),
                shovan_price=float(request.POST.get('shovan_price', 0)),
                
                # Shulov
                shulov_seats=int(request.POST.get('shulov_seats', 0)),
                shulov_available_seats=int(request.POST.get('shulov_seats', 0)),
                shulov_price=float(request.POST.get('shulov_price', 0)),
            )
            # Log activity
            log_employee_activity(request.user, 'create_train', f"Created train route: {train_route.origin} to {train_route.destination}")
            messages.success(request, 'Train route created successfully.')
            return redirect('train_routes')
        except Exception as e:
            messages.error(request, f'Error creating train route: {str(e)}')
    
    return render(request, 'employee/create_train_route.html')

@login_required
def update_train_route(request, route_id):
    route = get_object_or_404(TrainRoute, id=route_id)

    if request.method == 'POST':
        try:
            # Calculate how many seats were booked for each class
            ac_booked = route.ac_seats - route.ac_available_seats
            first_class_booked = route.first_class_seats - route.first_class_available_seats
            shovan_chair_booked = route.shovan_chair_seats - route.shovan_chair_available_seats
            shovan_booked = route.shovan_seats - route.shovan_available_seats
            shulov_booked = route.shulov_seats - route.shulov_available_seats
            
            # Update route with new data
            route.train_name = request.POST.get('train_name')
            route.train_number = request.POST.get('train_number')
            route.origin = request.POST.get('from_location')  # Template uses 'from_location'
            route.destination = request.POST.get('to_location')  # Template uses 'to_location'
            route.departure_time = request.POST.get('departure_time')
            route.arrival_time = request.POST.get('arrival_time')
            
            # Update seat counts - maintain booked seats
            route.ac_seats = int(request.POST.get('ac_seats', 0))
            route.ac_available_seats = route.ac_seats - ac_booked
            route.ac_price = float(request.POST.get('ac_price', 0))
            
            route.first_class_seats = int(request.POST.get('first_class_seats', 0))
            route.first_class_available_seats = route.first_class_seats - first_class_booked
            route.first_class_price = float(request.POST.get('first_class_price', 0))
            
            route.shovan_chair_seats = int(request.POST.get('shovan_chair_seats', 0))
            route.shovan_chair_available_seats = route.shovan_chair_seats - shovan_chair_booked
            route.shovan_chair_price = float(request.POST.get('shovan_chair_price', 0))
            
            route.shovan_seats = int(request.POST.get('shovan_seats', 0))
            route.shovan_available_seats = route.shovan_seats - shovan_booked
            route.shovan_price = float(request.POST.get('shovan_price', 0))
            
            route.shulov_seats = int(request.POST.get('shulov_seats', 0))
            route.shulov_available_seats = route.shulov_seats - shulov_booked
            route.shulov_price = float(request.POST.get('shulov_price', 0))
            
            route.save()
            # Log activity
            log_employee_activity(request.user, 'update_train', f"Updated train route: {route.origin} to {route.destination}")
            messages.success(request, 'Train route updated successfully.')
            return redirect('train_routes')
        except Exception as e:
            messages.error(request, f'Error updating train route: {str(e)}')

    return render(request, 'employee/update_train_route.html', {'route': route})

# Delete bus route view
@login_required
def delete_train_route(request, route_id):
    route = get_object_or_404(TrainRoute, id=route_id)

    if request.method == 'POST':
        route_info = f"{route.origin} to {route.destination}"
        route.delete()  # Delete the train route
        # Log activity
        log_employee_activity(request.user, 'delete_train', f"Deleted train route: {route_info}")
        messages.success(request, 'Train route deleted successfully.')
        return redirect('train_routes')  # Redirect to the dashboard or a relevant page

    return render(request, 'employee/delete_train_route.html', {'route': route})


@login_required
def create_air_routes(request):
    if request.method == 'POST':
        form = AirRouteForm(request.POST)
        if form.is_valid():
            air_route = form.save(commit=False)
            air_route.employee = request.user  # Link the Train route to the currently logged-in employee
            air_route.save()  # Save the train route
            messages.success(request, 'Air route created successfully.')
            return redirect('air_routes')  # Redirect to dashboard after successful creation
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = AirRouteForm()  # If GET request, show the empty form

    return render(request, 'employee/create_air_route.html', {'form': form})

@login_required
def update_air_route(request, route_id):
    route = get_object_or_404(AirRoute, id=route_id)

    if request.method == 'POST':
        try:
            # Update route with new data
            route.airline_name = request.POST.get('airline_name')
            route.origin = request.POST.get('from_location')  # Template uses 'from_location'
            route.destination = request.POST.get('to_location')  # Template uses 'to_location'
            route.departure_time = request.POST.get('departure_time')
            
            # Update seat counts and prices
            route.economy_seats = int(request.POST.get('economy_seats', 0))
            route.economy_price = float(request.POST.get('economy_price', 0))
            
            route.premium_economy_seats = int(request.POST.get('premium_economy_seats', 0))
            route.premium_economy_price = float(request.POST.get('premium_economy_price', 0))
            
            route.business_seats = int(request.POST.get('business_seats', 0))
            route.business_price = float(request.POST.get('business_price', 0))
            
            route.first_class_seats = int(request.POST.get('first_class_seats', 0))
            route.first_class_price = float(request.POST.get('first_class_price', 0))
            
            route.save()
            # Log activity
            log_employee_activity(request.user, 'update_air', f"Updated air route: {route.origin} to {route.destination}")
            messages.success(request, 'Air route updated successfully.')
            return redirect('air_routes')
        except Exception as e:
            messages.error(request, f'Error updating air route: {str(e)}')

    return render(request, 'employee/update_air_route.html', {'route': route})

# Delete bus route view
@login_required
def delete_air_route(request, route_id):
    route = get_object_or_404(AirRoute, id=route_id)

    if request.method == 'POST':
        route.delete()  # Delete the train route
        messages.success(request, 'Train route deleted successfully.')
        return redirect('air_routes')  # Redirect to the dashboard or a relevant page

    return render(request, 'employee/delete_air_route.html', {'route': route})

@login_required
def create_launch_routes(request):
    if request.method == 'POST':
        form = LaunchRouteForm(request.POST)
        if form.is_valid():
            air_route = form.save(commit=False)
            air_route.employee = request.user  # Link the Train route to the currently logged-in employee
            air_route.save()  # Save the train route
            messages.success(request, 'Air route created successfully.')
            return redirect('launch_routes')  # Redirect to dashboard after successful creation
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = LaunchRouteForm()  # If GET request, show the empty form

    return render(request, 'employee/create_launch_route.html', {'form': form})

@login_required
def update_launch_route(request, route_id):
    route = get_object_or_404(LaunchRoute, id=route_id)

    if request.method == 'POST':
        try:
            # Update route with new data
            route.launch_name = request.POST.get('launch_name')
            route.origin = request.POST.get('from_location')  # Template uses 'from_location'
            route.destination = request.POST.get('to_location')  # Template uses 'to_location'
            route.departure_time = request.POST.get('departure_time')
            
            # Update cabin/seat counts
            route.total_single_cabins = int(request.POST.get('total_single_cabins', 10))
            route.single_cabin_price = float(request.POST.get('single_cabin_price', 0))
            
            route.total_double_cabins = int(request.POST.get('total_double_cabins', 5))
            route.double_cabin_price = float(request.POST.get('double_cabin_price', 0))
            
            route.total_ac_seats = int(request.POST.get('total_ac_seats', 50))
            route.ac_chair_price = float(request.POST.get('ac_chair_price', 0))
            
            route.total_normal_seats = int(request.POST.get('total_normal_seats', 60))
            route.normal_chair_price = float(request.POST.get('normal_chair_price', 0))
            
            route.save()
            # Log activity
            log_employee_activity(request.user, 'update_launch', f"Updated launch route: {route.origin} to {route.destination}")
            messages.success(request, 'Launch route updated successfully.')
            return redirect('launch_routes')
        except Exception as e:
            messages.error(request, f'Error updating launch route: {str(e)}')

    return render(request, 'employee/update_launch_route.html', {'route': route})

# Delete bus route view
@login_required
def delete_launch_route(request, route_id):
    route = get_object_or_404(LaunchRoute, id=route_id)

    if request.method == 'POST':
        route.delete()  # Delete the train route
        messages.success(request, 'Train route deleted successfully.')
        return redirect('launch_routes')  # Redirect to the dashboard or a relevant page

    return render(request, 'employee/delete_launch_route.html', {'route': route})


# New views for employee management system
from django.contrib.auth.models import User
from bus.models import Booking as BusBooking
from train.models import Booking as TrainBooking
from air.models import AirBooking
from launch.models import LaunchBooking

@login_required
def user_panel(request):
    """View all users with search and filter"""
    from django.contrib.auth import get_user_model
    User = get_user_model()
    # Filter out employees - only show normal users (no employee_id)
    users = User.objects.filter(employee_id__isnull=True).order_by('-date_joined')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        users = users.filter(
            username__icontains=search_query
        ) | users.filter(
            email__icontains=search_query
        )
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter == 'active':
        users = users.filter(is_active=True)
    elif status_filter == 'banned':
        users = users.filter(is_active=False)
    
    # Statistics - only count normal users (not employees)
    from django.contrib.auth import get_user_model
    UserModel = get_user_model()
    total_users = UserModel.objects.filter(employee_id__isnull=True).count()
    active_users = UserModel.objects.filter(employee_id__isnull=True, is_active=True).count()
    banned_users = UserModel.objects.filter(employee_id__isnull=True, is_active=False).count()
    
    context = {
        'users': users,
        'total_users': total_users,
        'active_users': active_users,
        'banned_users': banned_users,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    return render(request, 'employee/user_panel.html', context)


@login_required
def user_details(request, user_id):
    """View detailed information about a specific user"""
    from django.contrib.auth import get_user_model
    User = get_user_model()
    viewed_user = get_object_or_404(User, id=user_id)
    
    # Get user's bookings by matching email (since bookings don't have user foreign key)
    bus_bookings = BusBooking.objects.filter(customer_email=viewed_user.email)
    train_bookings = TrainBooking.objects.filter(email=viewed_user.email)
    air_bookings = AirBooking.objects.filter(email=viewed_user.email)
    launch_bookings = LaunchBooking.objects.filter(email=viewed_user.email)
    
    # Add booking_type to each booking
    for booking in bus_bookings:
        booking.booking_type = 'bus'
    for booking in train_bookings:
        booking.booking_type = 'train'
    for booking in air_bookings:
        booking.booking_type = 'air'
    for booking in launch_bookings:
        booking.booking_type = 'launch'
    
    # Combine all bookings
    all_bookings = list(bus_bookings) + list(train_bookings) + list(air_bookings) + list(launch_bookings)
    
    total_bookings = len(all_bookings)
    
    # Get user's forum posts
    from prof.models import TravelExperience
    user_posts = TravelExperience.objects.filter(user=viewed_user).order_by('-created_at')
    
    # Get user's activity logs
    from Main.models import UserActivity
    activity_logs = UserActivity.objects.filter(user=viewed_user).order_by('-timestamp')
    
    context = {
        'viewed_user': viewed_user,
        'total_bookings': total_bookings,
        'bookings': all_bookings,
        'posts': user_posts,
        'activity_logs': activity_logs,
    }
    return render(request, 'employee/user_details.html', context)


@login_required
def ban_user(request, user_id):
    """Ban a user"""
    if request.method == 'POST':
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = get_object_or_404(User, id=user_id)
        user.is_active = False
        user.save()
        messages.success(request, f'User {user.username} has been banned.')
    return redirect('user_panel')


@login_required
def unban_user(request, user_id):
    """Unban a user"""
    if request.method == 'POST':
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = get_object_or_404(User, id=user_id)
        user.is_active = True
        user.save()
        messages.success(request, f'User {user.username} has been unbanned.')
    return redirect('user_panel')


@login_required
def employee_panel(request):
    """View all employees and their activities"""
    from django.contrib.auth import get_user_model
    from bus.models import BusRoute
    from train.models import TrainRoute
    from launch.models import LaunchRoute
    from air.models import AirRoute
    from django.db.models import Count
    
    User = get_user_model()
    # Only show users with employee_id (actual employees)
    employees = User.objects.filter(employee_id__isnull=False).order_by('-date_joined')
    
    # Calculate activity statistics for each employee
    total_routes_added = 0
    total_routes_updated = 0
    total_routes_deleted = 0
    
    for employee in employees:
        # Count activities for this employee
        emp_instance = Employee.objects.get(id=employee.id)
        
        # Count create activities
        create_activities = EmployeeActivity.objects.filter(
            employee=emp_instance,
            action__in=['create_bus', 'create_train', 'create_launch', 'create_air']
        ).count()
        
        # Count update activities
        update_activities = EmployeeActivity.objects.filter(
            employee=emp_instance,
            action__in=['update_bus', 'update_train', 'update_launch', 'update_air']
        ).count()
        
        # Count delete activities
        delete_activities = EmployeeActivity.objects.filter(
            employee=emp_instance,
            action__in=['delete_bus', 'delete_train', 'delete_launch', 'delete_air']
        ).count()
        
        employee.routes_added = create_activities
        employee.routes_updated = update_activities
        employee.routes_deleted = delete_activities
        
        # Calculate activity level
        total_activity = employee.routes_added + employee.routes_updated + employee.routes_deleted
        if total_activity == 0:
            employee.activity_level = 'Low Activity'
        elif total_activity < 5:
            employee.activity_level = 'Low Activity'
        elif total_activity < 10:
            employee.activity_level = 'Medium Activity'
        else:
            employee.activity_level = 'High Activity'
        
        total_routes_added += employee.routes_added
        total_routes_updated += employee.routes_updated
        total_routes_deleted += employee.routes_deleted
    
    context = {
        'employees': employees,
        'total_employees': employees.count(),
        'total_routes_added': total_routes_added,
        'total_routes_updated': total_routes_updated,
        'total_routes_deleted': total_routes_deleted,
    }
    return render(request, 'employee/employee_panel.html', context)


@login_required
def employee_booking_history(request):
    """View all bookings across all services"""
    # Get all bookings (without ordering by booking_date since field names vary)
    bus_bookings = BusBooking.objects.all()
    train_bookings = TrainBooking.objects.all()
    air_bookings = AirBooking.objects.all()
    launch_bookings = LaunchBooking.objects.all()
    
    # Add booking_type and unified name field to each booking for template
    for booking in bus_bookings:
        booking.booking_type = 'bus'
        booking.customer_display_name = booking.customer_name
    for booking in train_bookings:
        booking.booking_type = 'train'
        booking.customer_display_name = booking.name
    for booking in air_bookings:
        booking.booking_type = 'air'
        booking.customer_display_name = booking.name
    for booking in launch_bookings:
        booking.booking_type = 'launch'
        booking.customer_display_name = booking.name
    
    # Combine all bookings
    all_bookings = list(bus_bookings) + list(train_bookings) + list(air_bookings) + list(launch_bookings)
    
    # Statistics
    bus_count = bus_bookings.count()
    train_count = train_bookings.count()
    air_count = air_bookings.count()
    launch_count = launch_bookings.count()
    
    context = {
        'bookings': all_bookings,
        'bus_bookings': bus_count,
        'train_bookings': train_count,
        'air_bookings': air_count,
        'launch_bookings': launch_count,
    }
    return render(request, 'employee/employee_booking_history.html', context)


