from django.db import models


class BusOperator(models.Model):
    name = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='operator_logos/', blank=True, null=True)
    rating = models.FloatField(default=0.0)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class BusRoute(models.Model):
    BUS_TYPE_CHOICES = [
        ('AC', 'Air Conditioned'),
        ('NON_AC', 'Non Air Conditioned'),
        ('SLEEPER_AC', 'AC Sleeper'),
        ('SLEEPER_NON_AC', 'Non-AC Sleeper'),
        ('SEMI_SLEEPER', 'Semi Sleeper'),
        ('LUXURY', 'Luxury'),
    ]

    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField(null=True, blank=True)
    available_seats = models.IntegerField()
    total_seats = models.IntegerField(default=40)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    operator = models.ForeignKey(BusOperator, on_delete=models.CASCADE, null=True, blank=True)
    amenities = models.TextField(blank=True, help_text="Comma-separated amenities like WiFi, TV, etc.")
    bus_type = models.CharField(max_length=20, choices=BUS_TYPE_CHOICES, default='NON_AC')
    bus_number = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return f"{self.operator.name} - {self.origin} to {self.destination}"

    @property
    def duration(self):
        if self.arrival_time:
            duration = self.arrival_time - self.departure_time
            hours = duration.total_seconds() // 3600
            minutes = (duration.total_seconds() % 3600) // 60
            return f"{int(hours)}h {int(minutes)}m"
        return "N/A"

    class Meta:
        ordering = ['departure_time']


class Booking(models.Model):
    STATUS_CHOICES = [
        ('reserved', 'Reserved'),
        ('paid', 'Paid'),
        ('canceled', 'Canceled'),
    ]

    customer_name = models.CharField(max_length=100)
    customer_email = models.EmailField()
    route = models.ForeignKey(BusRoute, on_delete=models.CASCADE)
    seats = models.PositiveIntegerField()
    booking_date = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    seat_numbers = models.CharField(max_length=255, blank=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='reserved')
    payment_status = models.CharField(max_length=20, default='Pending')

    def __str__(self):
        return f"Booking for {self.customer_name} on {self.route}"

    class Meta:
        ordering = ['-booking_date']