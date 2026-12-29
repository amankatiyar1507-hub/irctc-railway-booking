import random
from django.contrib.auth.models import User
from django.db import models

class Station(models.Model):
    code=models.CharField(max_length=100, unique=True)
    name=models.CharField(max_length=100)
    city=models.CharField(max_length=100)
    state=models.CharField(max_length=100)
    zone=models.CharField(max_length=10,blank=True,null=True)

    def save(self, *args, **kwargs):
        self.code = self.code.upper().strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Train(models.Model):
    TRAIN_TYPES=[
        ('EXPRESS', 'Express'),
        ('SUPERFAST', 'Superfast'),
        ('RAJDHANI', 'Rajdhani'),
        ('SHATABDI', 'Shatabdi'),
        ('PASSENGER', 'Passenger'),
        ('VANDE_BHARAT', 'Vande Bharat'),

    ]

    train_number = models.CharField(max_length=10, unique=True)  # e.g., 14151
    train_name = models.CharField(max_length=100)
    train_type = models.CharField(max_length=20, choices=TRAIN_TYPES, default='EXPRESS')
    source = models.ForeignKey(Station, on_delete=models.CASCADE, related_name='origin_trains')
    destination = models.ForeignKey(Station, on_delete=models.CASCADE, related_name='destination_trains')
    departure_time = models.TimeField()
    arrival_time = models.TimeField()
    running_days = models.CharField(max_length=50, default="Daily")  # e.g., Mon,Wed,Fri or Daily
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.train_number} - {self.train_name}"
    

class TrainRoute(models.Model):
    train = models.ForeignKey(Train, on_delete=models.CASCADE, related_name='routes')
    station = models.ForeignKey(Station, on_delete=models.CASCADE)
    stop_number = models.PositiveIntegerField()  # 1, 2, 3...
    arrival_time = models.TimeField(blank=True, null=True)
    departure_time = models.TimeField(blank=True, null=True)
    day_number = models.PositiveIntegerField(default=1)
    distance_from_source = models.PositiveIntegerField(default=0)  # in km

    class Meta:
        ordering = ['stop_number']
        unique_together = ('train', 'station')

    def __str__(self):
        return f"{self.train.train_number} - {self.station.code} (Stop {self.stop_number})"


class TrainClass(models.Model):
    CLASS_CHOICES = [
        ('1A', 'AC First Class (1A)'),
        ('2A', 'AC 2 Tier (2A)'),
        ('3A', 'AC 3 Tier (3A)'),
        ('SL', 'Sleeper (SL)'),
        ('CC', 'AC Chair Car (CC)'),
        ('2S', 'Second Sitting (2S)'),
    ]

    train = models.ForeignKey(Train, on_delete=models.CASCADE, related_name='classes')
    class_type = models.CharField(max_length=5, choices=CLASS_CHOICES)
    total_seats = models.PositiveIntegerField()
    available_seats = models.PositiveIntegerField()
    fare_per_km = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        unique_together = ('train', 'class_type')

    def __str__(self):
        return f"{self.train.train_number} - {self.class_type}"


class Booking(models.Model):
    STATUS_CHOICES = [
        ('CONFIRMED', 'Confirmed'),
        ('RAC', 'RAC'),
        ('WAITING', 'Waiting List'),
        ('CANCELLED', 'Cancelled'),
    ]

    pnr = models.CharField(max_length=10, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    train = models.ForeignKey(Train, on_delete=models.CASCADE)
    train_class = models.ForeignKey(TrainClass, on_delete=models.CASCADE)
    source_station = models.ForeignKey(Station, on_delete=models.CASCADE, related_name='boarding_bookings')
    destination_station = models.ForeignKey(Station, on_delete=models.CASCADE, related_name='alighting_bookings')
    journey_date = models.DateField()
    booking_date = models.DateTimeField(auto_now_add=True)
    total_fare = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='CONFIRMED')

    def generate_unique_pnr(self):
        while True:
            # 10-digit random number (first digit 1-9 so it's always 10 digits)
            pnr = str(random.randint(1000000000, 9999999999))
            if not Booking.objects.filter(pnr=pnr).exists():
                return pnr

    def save(self, *args, **kwargs):
        if not self.pnr:
            self.pnr = self.generate_unique_pnr()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"PNR: {self.pnr} ({self.train.train_number})"


class Passenger(models.Model):
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]

    BERTH_CHOICES = [
        ('NP', 'No Preference'),
        ('LB', 'Lower Berth'),
        ('MB', 'Middle Berth'),
        ('UB', 'Upper Berth'),
        ('SL', 'Side Lower'),
        ('SU', 'Side Upper'),
    ]

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='passengers')
    name = models.CharField(max_length=100)
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    berth_preference = models.CharField(max_length=2, choices=BERTH_CHOICES, default='NP')
    seat_number = models.CharField(max_length=20, blank=True, null=True)  # e.g., S4-42
    status = models.CharField(max_length=20, default='CNF')

    def __str__(self):
        return f"{self.name} ({self.booking.pnr})"
