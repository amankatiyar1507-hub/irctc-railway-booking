from django.core.management.base import BaseCommand
from booking.models import Station

STATIONS = [
    ("FBD", "Farrukhabad Junction", "Farrukhabad", "Uttar Pradesh", "NER"),
    ("CNB", "Kanpur Central", "Kanpur", "Uttar Pradesh", "NCR"),
    ("LKO", "Lucknow Charbagh", "Lucknow", "Uttar Pradesh", "NR"),
    ("GKP", "Gorakhpur Junction", "Gorakhpur", "Uttar Pradesh", "NER"),
    ("BSB", "Varanasi Junction", "Varanasi", "Uttar Pradesh", "NR"),
    ("PRYJ", "Prayagraj Junction", "Prayagraj", "Uttar Pradesh", "NCR"),
    ("AGC", "Agra Cantt", "Agra", "Uttar Pradesh", "NCR"),
    ("MTJ", "Mathura Junction", "Mathura", "Uttar Pradesh", "NCR"),
    ("GZB", "Ghaziabad Junction", "Ghaziabad", "Uttar Pradesh", "NR"),
    ("AYC", "Ayodhya Cantt", "Ayodhya", "Uttar Pradesh", "NR"),
    ("JHS", "Jhansi Junction", "Jhansi", "Uttar Pradesh", "NCR"),
    ("MB", "Moradabad Junction", "Moradabad", "Uttar Pradesh", "NR"),
    ("BE", "Bareilly Junction", "Bareilly", "Uttar Pradesh", "NR"),
    ("NDLS", "New Delhi", "New Delhi", "Delhi", "NR"),
    ("DLI", "Old Delhi Junction", "Delhi", "Delhi", "NR"),
    ("ANVT", "Anand Vihar Terminal", "New Delhi", "Delhi", "NR"),
    ("NZM", "Hazrat Nizamuddin", "New Delhi", "Delhi", "NR"),
    ("JP", "Jaipur Junction", "Jaipur", "Rajasthan", "NWR"),
    ("JU", "Jodhpur Junction", "Jodhpur", "Rajasthan", "NWR"),
    ("UDZ", "Udaipur City", "Udaipur", "Rajasthan", "NWR"),
    ("AII", "Ajmer Junction", "Ajmer", "Rajasthan", "NWR"),
    ("KOTA", "Kota Junction", "Kota", "Rajasthan", "WCR"),
    ("ADI", "Ahmedabad Junction", "Ahmedabad", "Gujarat", "WR"),
    ("BRC", "Vadodara Junction", "Vadodara", "Gujarat", "WR"),
    ("ST", "Surat", "Surat", "Gujarat", "WR"),
    ("RJT", "Rajkot Junction", "Rajkot", "Gujarat", "WR"),
    ("CSMT", "Chhatrapati Shivaji Maharaj Terminus", "Mumbai", "Maharashtra", "CR"),
    ("MMCT", "Mumbai Central", "Mumbai", "Maharashtra", "WR"),
    ("LTT", "Lokmanya Tilak Terminus", "Mumbai", "Maharashtra", "CR"),
    ("PUNE", "Pune Junction", "Pune", "Maharashtra", "CR"),
    ("NGP", "Nagpur Junction", "Nagpur", "Maharashtra", "SECR"),
    ("BPL", "Bhopal Junction", "Bhopal", "Madhya Pradesh", "WCR"),
    ("INDB", "Indore Junction", "Indore", "Madhya Pradesh", "WR"),
    ("GWL", "Gwalior Junction", "Gwalior", "Madhya Pradesh", "NCR"),
    ("HWH", "Howrah Junction", "Kolkata", "West Bengal", "ER"),
    ("SDAH", "Sealdah", "Kolkata", "West Bengal", "ER"),
    ("NJP", "New Jalpaiguri", "Siliguri", "West Bengal", "NFR"),
    ("PNBE", "Patna Junction", "Patna", "Bihar", "ECR"),
    ("GAYA", "Gaya Junction", "Gaya", "Bihar", "ECR"),
    ("RNC", "Ranchi Junction", "Ranchi", "Jharkhand", "SER"),
    ("HTE", "Hatia", "Ranchi", "Jharkhand", "SER"),
    ("BBS", "Bhubaneswar", "Bhubaneswar", "Odisha", "ECoR"),
    ("PURI", "Puri", "Puri", "Odisha", "ECoR"),
    ("VSKP", "Visakhapatnam Junction", "Visakhapatnam", "Andhra Pradesh", "ECoR"),
    ("BZA", "Vijayawada Junction", "Vijayawada", "Andhra Pradesh", "SCR"),
    ("SC", "Secunderabad Junction", "Secunderabad", "Telangana", "SCR"),
    ("HYB", "Hyderabad Deccan", "Hyderabad", "Telangana", "SCR"),
    ("SBC", "KSR Bengaluru", "Bengaluru", "Karnataka", "SWR"),
    ("MAS", "Puratchi Thalaivar Dr. M.G. Ramachandran Central", "Chennai", "Tamil Nadu", "SR"),
    ("ERS", "Ernakulam Junction", "Kochi", "Kerala", "SR"),
]


class Command(BaseCommand):
    help = "Seed 50 Indian Railway stations"

    def handle(self, *args, **options):
        station_fields = {f.name for f in Station._meta.get_fields()}
        created_count = 0

        for code, name, city, state, zone in STATIONS:
            defaults = {"name": name}
            if "city" in station_fields:
                defaults["city"] = city
            if "state" in station_fields:
                defaults["state"] = state
            if "zone" in station_fields:
                defaults["zone"] = zone

            _, created = Station.objects.get_or_create(
                code=code,
                defaults=defaults,
            )
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f"{created_count} stations added."))