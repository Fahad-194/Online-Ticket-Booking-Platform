from django.db import models
from django.utils import timezone


class LaunchRoute(models.Model):
    # Basic route information
    launch_name = models.CharField(max_length=100, default='Launch')
    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    departure_time = models.DateTimeField()
    
    # 3rd Floor - Cabins (River side, both sides)
    # Single Cabins: S-L1 to S-L5 (left), S-R1 to S-R5 (right) = 10 total
    # Double Cabins: D-L1 to D-L3 (left), D-R1 to D-R2 (right) = 5 total
    total_single_cabins = models.IntegerField(default=10, help_text="Total single cabins (5 left + 5 right)")
    single_cabin_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    total_double_cabins = models.IntegerField(default=5, help_text="Total double cabins (3 left + 2 right)")
    double_cabin_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # 2nd Floor - AC Chair Seats
    # AC seats numbered: AC-1 to AC-50
    total_ac_seats = models.IntegerField(default=50, help_text="Total AC chair seats on 2nd floor")
    ac_chair_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # 1st Floor - Normal Chair Seats
    # Normal seats numbered: N-1 to N-60
    total_normal_seats = models.IntegerField(default=60, help_text="Total normal chair seats on 1st floor")
    normal_chair_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.launch_name}: {self.origin} to {self.destination}"
    
    def get_available_single_cabins(self):
        """Get list of available single cabin numbers"""
        booked_cabins = LaunchBooking.objects.filter(
            route=self,
            seat_class='single_cabin',
            status='paid'
        ).values_list('seat_numbers', flat=True)
        
        booked_cabin_list = []
        for booking in booked_cabins:
            if booking:
                booked_cabin_list.extend(booking.split(','))
        
        all_cabins = []
        # Generate cabins based on total_single_cabins
        # Split evenly between left and right sides
        cabins_per_side = self.total_single_cabins // 2
        remainder = self.total_single_cabins % 2
        
        # Left side single cabins
        for i in range(1, cabins_per_side + 1):
            all_cabins.append(f'S-L{i}')
        # Right side single cabins (add remainder to right side)
        for i in range(1, cabins_per_side + remainder + 1):
            all_cabins.append(f'S-R{i}')
        
        available = [cabin for cabin in all_cabins if cabin not in booked_cabin_list]
        return available
    
    def get_available_double_cabins(self):
        """Get list of available double cabin numbers"""
        booked_cabins = LaunchBooking.objects.filter(
            route=self,
            seat_class='double_cabin',
            status='paid'
        ).values_list('seat_numbers', flat=True)
        
        booked_cabin_list = []
        for booking in booked_cabins:
            if booking:
                booked_cabin_list.extend(booking.split(','))
        
        all_cabins = []
        # Generate cabins based on total_double_cabins
        # Split evenly between left and right sides
        cabins_per_side = self.total_double_cabins // 2
        remainder = self.total_double_cabins % 2
        
        # Left side double cabins
        for i in range(1, cabins_per_side + remainder + 1):
            all_cabins.append(f'D-L{i}')
        # Right side double cabins
        for i in range(1, cabins_per_side + 1):
            all_cabins.append(f'D-R{i}')
        
        available = [cabin for cabin in all_cabins if cabin not in booked_cabin_list]
        return available
    
    def get_available_ac_seats(self):
        """Get list of available AC seat numbers"""
        booked_seats = LaunchBooking.objects.filter(
            route=self,
            seat_class='ac_chair',
            status='paid'
        ).values_list('seat_numbers', flat=True)
        
        booked_seat_list = []
        for booking in booked_seats:
            if booking:
                booked_seat_list.extend(booking.split(','))
        
        all_seats = [f'AC-{i}' for i in range(1, self.total_ac_seats + 1)]
        available = [seat for seat in all_seats if seat not in booked_seat_list]
        return available
    
    def get_available_normal_seats(self):
        """Get list of available normal seat numbers"""
        booked_seats = LaunchBooking.objects.filter(
            route=self,
            seat_class='normal_chair',
            status='paid'
        ).values_list('seat_numbers', flat=True)
        
        booked_seat_list = []
        for booking in booked_seats:
            if booking:
                booked_seat_list.extend(booking.split(','))
        
        all_seats = [f'N-{i}' for i in range(1, self.total_normal_seats + 1)]
        available = [seat for seat in all_seats if seat not in booked_seat_list]
        return available
    
    def mark_single_cabin_booked(self, cabin_numbers):
        """Mark single cabins as booked - no action needed as we track via bookings"""
        pass
    
    def mark_double_cabin_booked(self, cabin_numbers):
        """Mark double cabins as booked - no action needed as we track via bookings"""
        pass
    
    def mark_ac_seat_booked(self, seat_numbers):
        """Mark AC seats as booked - no action needed as we track via bookings"""
        pass
    
    def mark_normal_seat_booked(self, seat_numbers):
        """Mark normal seats as booked - no action needed as we track via bookings"""
        pass
    
    def restore_single_cabin(self, cabin_numbers):
        """Restore single cabins - no action needed as we track via bookings"""
        pass
    
    def restore_double_cabin(self, cabin_numbers):
        """Restore double cabins - no action needed as we track via bookings"""
        pass
    
    def restore_ac_seat(self, seat_numbers):
        """Restore AC seats - no action needed as we track via bookings"""
        pass
    
    def restore_normal_seat(self, seat_numbers):
        """Restore normal seats - no action needed as we track via bookings"""
        pass


class LaunchBooking(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    route = models.ForeignKey('LaunchRoute', on_delete=models.CASCADE)
    seat_class = models.CharField(max_length=50, choices=[
        ('single_cabin', 'Single Cabin (3rd Floor - River Side)'),
        ('double_cabin', 'Double Cabin (3rd Floor - River Side)'),
        ('ac_chair', 'AC Chair (2nd Floor)'),
        ('normal_chair', 'Normal Chair (1st Floor)')
    ])
    seats_reserved = models.IntegerField()
    seat_numbers = models.CharField(max_length=500, default='', help_text="Comma-separated seat/cabin numbers")
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='reserved', choices=[
        ('reserved', 'Reserved'),
        ('paid', 'Paid'),
        ('canceled', 'Canceled')
    ])
    booking_date = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f'Booking by {self.name} for {self.route} - {self.seat_class}'









