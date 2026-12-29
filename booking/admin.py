from django.contrib import admin

from .models import Booking, Passenger, Station, Train, TrainClass, TrainRoute


class TrainRouteInline(admin.TabularInline):
    model = TrainRoute
    extra = 1
    autocomplete_fields = ("station",)
    ordering = ("stop_number",)


class TrainClassInline(admin.TabularInline):
    model = TrainClass
    extra = 1
    fields = ("class_type", "total_seats", "available_seats", "fare_per_km")


class PassengerInline(admin.TabularInline):
    model = Passenger
    extra = 0
    fields = ("name", "age", "gender", "berth_preference", "seat_number", "status")


@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "city", "state", "zone")
    search_fields = ("code", "name", "city", "state")
    list_filter = ("state", "zone")
    ordering = ("code",)


@admin.register(Train)
class TrainAdmin(admin.ModelAdmin):
    list_display = (
        "train_number",
        "train_name",
        "train_type",
        "source",
        "destination",
        "departure_time",
        "arrival_time",
        "running_days",
        "is_active",
    )
    list_filter = ("train_type", "is_active", "source", "destination")
    search_fields = ("train_number", "train_name", "source__code", "destination__code")
    autocomplete_fields = ("source", "destination")
    inlines = (TrainClassInline, TrainRouteInline)
    list_editable = ("is_active",)


@admin.register(TrainRoute)
class TrainRouteAdmin(admin.ModelAdmin):
    list_display = (
        "train",
        "stop_number",
        "station",
        "arrival_time",
        "departure_time",
        "day_number",
        "distance_from_source",
    )
    list_filter = ("train", "day_number")
    search_fields = ("train__train_number", "train__train_name", "station__code", "station__name")
    autocomplete_fields = ("train", "station")
    ordering = ("train", "stop_number")


@admin.register(TrainClass)
class TrainClassAdmin(admin.ModelAdmin):
    list_display = ("train", "class_type", "total_seats", "available_seats", "fare_per_km")
    list_filter = ("class_type", "train__train_type")
    search_fields = ("train__train_number", "train__train_name")
    autocomplete_fields = ("train",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "pnr",
        "user",
        "train",
        "train_class",
        "source_station",
        "destination_station",
        "journey_date",
        "total_fare",
        "status",
    )
    list_filter = ("status", "journey_date", "train_class__class_type")
    search_fields = ("pnr", "user__username", "train__train_number", "passengers__name")
    autocomplete_fields = ("user", "train", "train_class", "source_station", "destination_station")
    readonly_fields = ("pnr", "booking_date")
    inlines = (PassengerInline,)
    date_hierarchy = "journey_date"


@admin.register(Passenger)
class PassengerAdmin(admin.ModelAdmin):
    list_display = ("name", "age", "gender", "berth_preference", "seat_number", "status", "booking")
    list_filter = ("gender", "berth_preference", "status")
    search_fields = ("name", "booking__pnr", "seat_number")
    autocomplete_fields = ("booking",)