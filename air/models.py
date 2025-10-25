from django.db import models
from django.utils import timezone


class AirRoute(models.Model):
    airline_name = models.CharField(max_length=100, default='Unknown Airline')
    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    departure_time = models.DateTimeField()

    # Economy Class (Most basic)
    economy_seats = models.IntegerField(default=0)
    economy_available_seats = models.IntegerField(default=0)
    economy_price = models.DecimalField(max_digits=10, decimal_places=2)

    # Premium Economy Class (Step up from economy)
    premium_economy_seats = models.IntegerField(default=0)
    premium_economy_available_seats = models.IntegerField(default=0)
    premium_economy_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Business Class (Comfort and productivity)
    business_seats = models.IntegerField(default=0)
    business_available_seats = models.IntegerField(default=0)
    business_price = models.DecimalField(max_digits=10, decimal_places=2)

    # First Class (Most luxurious)
    first_class_seats = models.IntegerField(default=0)
    first_class_available_seats = models.IntegerField(default=0)
    first_class_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.airline_name}: {self.origin} to {self.destination}"

class AirBooking(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    route = models.ForeignKey('AirRoute', on_delete=models.CASCADE)
    seat_class = models.CharField(max_length=50)
    seats_reserved = models.IntegerField()
    seat_numbers = models.CharField(max_length=500, blank=True, null=True)  # Store seat numbers
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='reserved')  # reserved or paid
    booking_date = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f'Booking by {self.name} for {self.route}'









