from datetime import time
from decimal import Decimal, ROUND_HALF_UP
from django.core.management.base import BaseCommand
from booking.models import Station, Train, TrainClass

try:
    from booking.models import TrainRoute
except ImportError:
    TrainRoute = None

# (train_no, name, code_list, dep_hm, arr_hm, distance_km, days)
CORRIDORS = [
    ("14101", "Ayodhya Kanpur Express", ["AYC", "LKO", "CNB"], (6, 15), (11, 10), 210, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("14102", "Kanpur Ayodhya Express", ["CNB", "LKO", "AYC"], (6, 45), (11, 20), 210, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("15083", "Chhapra Farrukhabad Exp", ["CNB", "FBD"], (6, 30), (9, 15), 140, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("15084", "Utsarg Express", ["FBD", "CNB"], (18, 30), (21, 15), 140, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12003", "Lucknow New Delhi Shatabdi", ["LKO", "CNB", "GZB", "NDLS"], (15, 35), (21, 45), 515, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12004", "New Delhi Lucknow Shatabdi", ["NDLS", "GZB", "CNB", "LKO"], (6, 10), (12, 25), 515, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12417", "Prayagraj New Delhi Exp", ["PRYJ", "CNB", "GZB", "NDLS"], (22, 10), (6, 55), 635, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12418", "Prayagraj Express", ["NDLS", "GZB", "CNB", "PRYJ"], (21, 5), (6, 50), 635, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12559", "Shiv Ganga Delhi Exp", ["BSB", "PRYJ", "CNB", "NDLS"], (19, 15), (8, 0), 760, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12560", "Shiv Ganga Express", ["NDLS", "CNB", "PRYJ", "BSB"], (20, 5), (8, 15), 760, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12555", "Gorakhdham Delhi Exp", ["GKP", "LKO", "BE", "MB", "ANVT"], (16, 35), (6, 20), 750, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12556", "Gorakhdham SF Express", ["ANVT", "MB", "BE", "LKO", "GKP"], (21, 25), (11, 5), 750, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12301", "Howrah Rajdhani", ["HWH", "PNBE", "PRYJ", "CNB", "NDLS"], (16, 50), (10, 5), 1450, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12302", "New Delhi Howrah Rajdhani", ["NDLS", "CNB", "PRYJ", "PNBE", "HWH"], (16, 55), (9, 55), 1450, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12951", "Mumbai Rajdhani", ["MMCT", "BRC", "ADI", "KOTA", "NDLS"], (17, 0), (8, 32), 1385, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12952", "Mumbai Central Rajdhani", ["NDLS", "KOTA", "ADI", "BRC", "MMCT"], (16, 30), (8, 15), 1385, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12001", "Bhopal Shatabdi", ["BPL", "JHS", "GWL", "AGC", "MTJ", "NDLS"], (14, 40), (22, 50), 705, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12002", "New Delhi Bhopal Shatabdi", ["NDLS", "MTJ", "AGC", "GWL", "JHS", "BPL"], (6, 0), (14, 27), 705, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12723", "Telangana Express", ["HYB", "SC", "NGP", "BPL", "JHS", "NDLS"], (6, 25), (8, 5), 1675, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12627", "Karnataka Express", ["SBC", "BZA", "SC", "NGP", "BPL", "NDLS"], (19, 20), (12, 40), 2400, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12801", "Purushottam Express", ["PURI", "BBS", "HWH", "GAYA", "PNBE", "PRYJ", "CNB", "NDLS"], (21, 55), (4, 50), 1920, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12859", "Gitanjali Express", ["CSMT", "NGP", "RNC", "HWH"], (6, 0), (13, 25), 1965, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
    ("12643", "Swarna Jayanti SF", ["ERS", "MAS", "BZA", "SC", "NGP", "BPL", "NZM"], (19, 10), (14, 35), 2850, "Wed,Sun"),
    ("12955", "Jaipur Superfast", ["MMCT", "ST", "BRC", "ADI", "JP"], (18, 40), (11, 35), 1150, "Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
]

CLASS_SPECS = [
    ("SL", Decimal("0.60"), 72),
    ("3A", Decimal("1.45"), 64),
    ("2A", Decimal("2.10"), 48),
    ("1A", Decimal("3.40"), 24),
]


class Command(BaseCommand):
    help = "Seed corridor trains, classes, and optional stops across the 50 stations"

    def handle(self, *args, **options):
        train_fields = {f.name for f in Train._meta.get_fields()}
        class_fields = {f.name for f in TrainClass._meta.get_fields()}
        created_trains = 0

        for t_no, name, codes, dep, arr, dist_km, days in CORRIDORS:
            stations = [Station.objects.filter(code=c).first() for c in codes]
            stations = [s for s in stations if s is not None]
            if len(stations) < 2:
                continue

            defaults = {
                "source": stations[0],
                "destination": stations[-1],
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

            if "distance_km" in train_fields:
                defaults["distance_km"] = dist_km
            elif "distance" in train_fields:
                defaults["distance"] = dist_km

            train, created = Train.objects.get_or_create(train_number=t_no, defaults=defaults)
            if created:
                created_trains += 1

            for cls_type, rate, seats in CLASS_SPECS:
                cls_defaults = {}
                if "fare_per_km" in class_fields:
                    cls_defaults["fare_per_km"] = rate.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                if "total_seats" in class_fields:
                    cls_defaults["total_seats"] = seats
                if "available_seats" in class_fields:
                    cls_defaults["available_seats"] = seats
                TrainClass.objects.get_or_create(train=train, class_type=cls_type, defaults=cls_defaults)

            if TrainRoute is not None:
                route_fields = {f.name for f in TrainRoute._meta.get_fields()}
                for idx, st in enumerate(stations, start=1):
                    r_defaults = {}
                    if "stop_number" in route_fields:
                        r_defaults["stop_number"] = idx
                    if "distance_from_source" in route_fields:
                        r_defaults["distance_from_source"] = int(dist_km * (idx - 1) / max(len(stations) - 1, 1))
                    TrainRoute.objects.get_or_create(train=train, station=st, defaults=r_defaults)

        # Pair remaining unlinked stations so every station has at least one train
        used_ids = set(Train.objects.values_list("source_id", flat=True)) | set(
            Train.objects.values_list("destination_id", flat=True)
        )
        remaining = list(Station.objects.exclude(id__in=used_ids).order_by("code"))
        next_num = 90001
        for i in range(0, len(remaining) - 1, 2):
            s1, s2 = remaining[i], remaining[i + 1]
            t_no = str(next_num)
            next_num += 1
            defaults = {
                "source": s1,
                "destination": s2,
                "departure_time": time(8, 0),
                "arrival_time": time(16, 30),
            }
            if "name" in train_fields:
                defaults["name"] = f"{s1.code} {s2.code} Express"
            if "runs_on_days" in train_fields:
                defaults["runs_on_days"] = "Mon,Tue,Wed,Thu,Fri,Sat,Sun"
            if "distance_km" in train_fields:
                defaults["distance_km"] = 600
            train, created = Train.objects.get_or_create(train_number=t_no, defaults=defaults)
            if created:
                created_trains += 1
            for cls_type, rate, seats in CLASS_SPECS[:3]:
                cls_defaults = {}
                if "fare_per_km" in class_fields:
                    cls_defaults["fare_per_km"] = rate
                if "total_seats" in class_fields:
                    cls_defaults["total_seats"] = seats
                if "available_seats" in class_fields:
                    cls_defaults["available_seats"] = seats
                TrainClass.objects.get_or_create(train=train, class_type=cls_type, defaults=cls_defaults)

        self.stdout.write(self.style.SUCCESS(f"Network seeding complete ({created_trains} new trains)."))