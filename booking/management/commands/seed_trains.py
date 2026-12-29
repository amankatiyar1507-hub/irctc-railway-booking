from datetime import time
from decimal import Decimal, ROUND_HALF_UP
from django.core.management.base import BaseCommand
from booking.models import Station, Train, TrainClass

# (train_number, name, source_code, dest_code, dep_time, arr_time, days, classes_list)
TRAINS = [
    ("15084", "Utsarg Express", "FBD", "CNB", (18, 30), (21, 15), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 180, 72), ("3A", 520, 64), ("2A", 760, 48)]),
    ("14102", "Kanpur Ayodhya Express", "CNB", "AYC", (6, 45), (11, 20), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 210, 72), ("3A", 580, 64), ("2A", 840, 48), ("1A", 1420, 24)]),
    ("12004", "Lucknow Shatabdi", "NDLS", "LKO", (6, 10), (12, 25), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("CC", 950, 78), ("3A", 1250, 64)]),
    ("12302", "Howrah Rajdhani", "NDLS", "HWH", (16, 55), (9, 55), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("3A", 2450, 64), ("2A", 3380, 48), ("1A", 4890, 24)]),
    ("12556", "Gorakhdham SF Express", "ANVT", "GKP", (21, 25), (11, 5), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 495, 72), ("3A", 1290, 64), ("2A", 1860, 48)]),
    ("12418", "Prayagraj Express", "NDLS", "PRYJ", (21, 5), (6, 50), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 410, 72), ("3A", 1090, 64), ("2A", 1560, 48)]),
    ("12560", "Shiv Ganga Express", "NDLS", "BSB", (20, 5), (8, 15), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 475, 72), ("3A", 1240, 64), ("2A", 1790, 48)]),
    ("12951", "Mumbai Rajdhani", "MMCT", "NDLS", (17, 0), (8, 32), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("3A", 2790, 64), ("2A", 3860, 48), ("1A", 5420, 24)]),
    ("12955", "Jaipur Superfast", "MMCT", "JP", (18, 40), (11, 35), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 620, 72), ("3A", 1620, 64), ("2A", 2310, 48)]),
    ("12269", "Chennai Duronto", "MAS", "NZM", (6, 35), (10, 40), "Tue,Sat",
     [("3A", 3150, 64), ("2A", 4290, 48), ("1A", 5980, 24)]),
    ("12723", "Telangana Express", "HYB", "NDLS", (6, 25), (8, 5), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 890, 72), ("3A", 2310, 64), ("2A", 3290, 48)]),
    ("12627", "Karnataka Express", "SBC", "NDLS", (19, 20), (12, 40), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 1040, 72), ("3A", 2680, 64), ("2A", 3810, 48)]),
    ("12801", "Purushottam Express", "PURI", "NDLS", (21, 55), (4, 50), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 860, 72), ("3A", 2240, 64), ("2A", 3180, 48)]),
    ("12309", "Patna Rajdhani", "PNBE", "NDLS", (19, 10), (7, 40), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("3A", 2180, 64), ("2A", 3020, 48), ("1A", 4350, 24)]),
    ("12002", "Bhopal Shatabdi", "NDLS", "BPL", (6, 0), (14, 27), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("CC", 1120, 78), ("3A", 1480, 64)]),
    ("12214", "Pune Duronto", "DLI", "PUNE", (22, 15), (18, 10), "Tue,Fri",
     [("3A", 2650, 64), ("2A", 3690, 48), ("1A", 5250, 24)]),
    ("12915", "Ashram Express", "ADI", "DLI", (19, 25), (9, 50), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 540, 72), ("3A", 1420, 64), ("2A", 2040, 48)]),
    ("12859", "Gitanjali Express", "CSMT", "HWH", (6, 0), (13, 25), "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
     [("SL", 980, 72), ("3A", 2540, 64), ("2A", 3610, 48)]),
    ("12643", "Swarna Jayanti SF", "ERS", "NZM", (19, 10), (14, 35), "Wed,Sun",
     [("SL", 1290, 72), ("3A", 3290, 64), ("2A", 4680, 48)]),
    ("15046", "Gorakhpur Okha Express", "GKP", "RJT", (4, 50), (18, 20), "Thu",
     [("SL", 940, 72), ("3A", 2430, 64), ("2A", 3470, 48)]),
]


class Command(BaseCommand):
    help = "Seed sample Indian Railway trains and classes"

    def handle(self, *args, **options):
        train_fields = {f.name for f in Train._meta.get_fields()}
        class_fields = {f.name for f in TrainClass._meta.get_fields()}

        created_trains = 0
        created_classes = 0

        for num, name, src_code, dst_code, dep, arr, days, classes_list in TRAINS:
            try:
                source = Station.objects.get(code=src_code)
                destination = Station.objects.get(code=dst_code)
            except Station.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(f"Skipped {num}: missing station {src_code} or {dst_code}")
                )
                continue

            defaults = {
                "source": source,
                "destination": destination,
                "departure_time": time(*dep),
                "arrival_time": time(*arr),
            }

            if "name" in train_fields:
                defaults["name"] = name
            elif "train_name" in train_fields:
                defaults["train_name"] = name

            if "runs_on_days" in train_fields:
                defaults["runs_on_days"] = days
            elif "days_of_run" in train_fields:
                defaults["days_of_run"] = days
            elif "days" in train_fields:
                defaults["days"] = days

            train, created = Train.objects.get_or_create(
                train_number=num,
                defaults=defaults,
            )
            if created:
                created_trains += 1

            for cls_type, fare, seats in classes_list:
                cls_defaults = {}

                if "fare_per_km" in class_fields:
                    rate = (Decimal(str(fare)) / Decimal("100")).quantize(
                        Decimal("0.01"), rounding=ROUND_HALF_UP
                    )
                    cls_defaults["fare_per_km"] = rate
                elif "fare" in class_fields:
                    cls_defaults["fare"] = fare
                elif "ticket_fare" in class_fields:
                    cls_defaults["ticket_fare"] = fare
                elif "price" in class_fields:
                    cls_defaults["price"] = fare
                elif "amount" in class_fields:
                    cls_defaults["amount"] = fare

                if "total_seats" in class_fields:
                    cls_defaults["total_seats"] = seats
                elif "seats" in class_fields:
                    cls_defaults["seats"] = seats

                if "available_seats" in class_fields:
                    cls_defaults["available_seats"] = seats

                _, cls_created = TrainClass.objects.get_or_create(
                    train=train,
                    class_type=cls_type,
                    defaults=cls_defaults,
                )
                if cls_created:
                    created_classes += 1

        self.stdout.write(
            self.style.SUCCESS(f"{created_trains} trains and {created_classes} classes added.")
        )