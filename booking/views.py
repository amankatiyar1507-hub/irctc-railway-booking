from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import PNRCheckForm, PassengerFormSet, TrainSearchForm
from .models import Booking, Passenger, Station, Train, TrainClass, TrainRoute


def _get_route_distance(train, source_station, destination_station):
    """
    Checks whether source comes before destination on TrainRoute.
    Returns distance in km (at least 1) or None if route is invalid.
    """
    routes = {
        r.station_id: r
        for r in TrainRoute.objects.filter(
            train=train,
            station_id__in=[source_station.id, destination_station.id],
        )
    }
    src_route = routes.get(source_station.id)
    dst_route = routes.get(destination_station.id)

    if src_route and dst_route:
        if src_route.stop_number >= dst_route.stop_number:
            return None
        distance = max(dst_route.distance_from_source - src_route.distance_from_source, 1)
        return distance

    # Fallback if intermediate TrainRoute rows aren't added yet
    if train.source_id == source_station.id and train.destination_id == destination_station.id:
        return 100
    return None


def _get_live_available_seats(train_class, journey_date):
    """
    Calculates live available seats for a specific journey_date by subtracting
    active (non-cancelled) booked passengers from total_seats.
    """
    booked_passengers = (
        Passenger.objects.filter(
            booking__train=train_class.train,
            booking__train_class=train_class,
            booking__journey_date=journey_date,
        )
        .exclude(booking__status="CANCELLED")
        .exclude(status="CAN")
        .count()
    )
    return max(train_class.total_seats - booked_passengers, 0)


def _assign_seat_number(train_class, journey_date, index):
    existing_count = (
        Passenger.objects.filter(
            booking__train=train_class.train,
            booking__train_class=train_class,
            booking__journey_date=journey_date,
        )
        .exclude(booking__status="CANCELLED")
        .exclude(seat_number__isnull=True)
        .exclude(seat_number="")
        .count()
    )
    seat_no = existing_count + index
    return f"{train_class.class_type}-{seat_no}"


def home(request):
    search_form = TrainSearchForm(request.GET or None)
    pnr_form = PNRCheckForm()
    featured_trains = Train.objects.filter(is_active=True).select_related("source", "destination")[:6]

    context = {
        "search_form": search_form,
        "pnr_form": pnr_form,
        "featured_trains": featured_trains,
    }
    return render(request, "booking/home.html", context)


def train_list(request):
    form = TrainSearchForm(request.GET or None)
    results = []
    source_station = None
    destination_station = None
    journey_date = None
    selected_class = ""

    if form.is_valid():
        source_station = form.cleaned_data["source"]
        destination_station = form.cleaned_data["destination"]
        journey_date = form.cleaned_data["journey_date"]
        selected_class = form.cleaned_data.get("class_type") or ""

        trains = (
            Train.objects.filter(is_active=True)
            .select_related("source", "destination")
            .prefetch_related("classes", "routes__station")
        )

        for train in trains:
            distance_km = _get_route_distance(train, source_station, destination_station)
            if distance_km is None:
                continue

            classes_qs = train.classes.all()
            if selected_class:
                classes_qs = classes_qs.filter(class_type=selected_class)

            class_options = []
            for tc in classes_qs:
                live_seats = _get_live_available_seats(tc, journey_date)
                estimated_fare = (Decimal(distance_km) * tc.fare_per_km).quantize(Decimal("0.01"))
                class_options.append(
                    {
                        "train_class": tc,
                        "live_seats": live_seats,
                        "estimated_fare": estimated_fare,
                    }
                )

            if class_options:
                results.append(
                    {
                        "train": train,
                        "distance_km": distance_km,
                        "class_options": class_options,
                    }
                )

    context = {
        "form": form,
        "results": results,
        "source_station": source_station,
        "destination_station": destination_station,
        "journey_date": journey_date,
        "selected_class": selected_class,
    }
    return render(request, "booking/train_list.html", context)


@login_required
@transaction.atomic
def book_ticket(request, train_id, class_id):
    train = get_object_or_404(Train, id=train_id, is_active=True)
    train_class = get_object_or_404(TrainClass, id=class_id, train=train)

    source_id = request.GET.get("source") or request.POST.get("source_station")
    destination_id = request.GET.get("destination") or request.POST.get("destination_station")
    journey_date_str = request.GET.get("journey_date") or request.POST.get("journey_date")

    if not source_id or not destination_id:
        messages.error(request, "Source aur destination station select karein.")
        return redirect("booking:home")

    source_station = get_object_or_404(Station, id=source_id)
    destination_station = get_object_or_404(Station, id=destination_id)

    if source_station == destination_station:
        messages.error(request, "Source aur destination station same nahi ho sakte.")
        return redirect("booking:home")

    try:
        journey_date = date.fromisoformat(journey_date_str)
    except (TypeError, ValueError):
        messages.error(request, "Valid journey date select karein.")
        return redirect("booking:home")

    if journey_date < timezone.localdate():
        messages.error(request, "Past date ke liye booking allowed nahi hai.")
        return redirect("booking:home")

    distance_km = _get_route_distance(train, source_station, destination_station)
    if distance_km is None:
        messages.error(request, "Selected stations is train ke route par nahi hain.")
        return redirect("booking:home")

    fare_per_passenger = (Decimal(distance_km) * train_class.fare_per_km).quantize(Decimal("0.01"))
    booking_draft = Booking(
        user=request.user,
        train=train,
        train_class=train_class,
        source_station=source_station,
        destination_station=destination_station,
        journey_date=journey_date,
        total_fare=Decimal("0.00"),
    )

    if request.method == "POST":
        formset = PassengerFormSet(request.POST, instance=booking_draft)
        if formset.is_valid():
            locked_class = TrainClass.objects.select_for_update().get(pk=train_class.pk)
            live_seats = _get_live_available_seats(locked_class, journey_date)

            active_forms = [
                f for f in formset.forms
                if f.cleaned_data
                and not f.cleaned_data.get("DELETE", False)
                and f.cleaned_data.get("name")
                and f.cleaned_data.get("age") is not None
            ]
            passenger_count = len(active_forms)

            if passenger_count == 0:
                messages.error(request, "Kam se kam 1 passenger ki detail bharein.")
            elif passenger_count > live_seats:
                messages.error(
                    request,
                    f"Sirf {live_seats} seats available hain, {passenger_count} passengers ke liye seat nahi hai.",
                )
            else:
                booking_draft.total_fare = (fare_per_passenger * passenger_count).quantize(Decimal("0.01"))
                booking_draft.status = "CONFIRMED"
                booking_draft.save()

                passengers = formset.save(commit=False)
                for obj in formset.deleted_objects:
                    obj.delete()

                for idx, passenger in enumerate(passengers, start=1):
                    passenger.booking = booking_draft
                    passenger.seat_number = _assign_seat_number(locked_class, journey_date, idx)
                    passenger.status = "CNF"
                    passenger.save()

                locked_class.available_seats = max(locked_class.available_seats - passenger_count, 0)
                locked_class.save(update_fields=["available_seats"])

                messages.success(request, f"Ticket book ho gaya! PNR: {booking_draft.pnr}")
                return redirect("booking:ticket_receipt", pnr=booking_draft.pnr)
    else:
        formset = PassengerFormSet(instance=booking_draft)

    live_seats = _get_live_available_seats(train_class, journey_date)
    context = {
        "train": train,
        "train_class": train_class,
        "source_station": source_station,
        "destination_station": destination_station,
        "journey_date": journey_date,
        "distance_km": distance_km,
        "fare_per_passenger": fare_per_passenger,
        "live_seats": live_seats,
        "formset": formset,
    }
    return render(request, "booking/book_ticket.html", context)


def pnr_status(request):
    form = PNRCheckForm(request.GET or request.POST or None)
    booking = None

    if (request.method == "POST" or "pnr" in request.GET) and form.is_valid():
        pnr = form.cleaned_data["pnr"]
        booking = (
            Booking.objects.filter(pnr=pnr)
            .select_related("train", "train_class", "source_station", "destination_station", "user")
            .prefetch_related("passengers")
            .first()
        )
        if not booking:
            messages.warning(request, f"PNR {pnr} ke liye koi booking nahi mili.")

    return render(request, "booking/pnr_status.html", {"form": form, "booking": booking})


@login_required
def my_bookings(request):
    bookings = (
        Booking.objects.filter(user=request.user)
        .select_related("train", "train_class", "source_station", "destination_station")
        .prefetch_related("passengers")
        .order_by("-booking_date")
    )
    return render(request, "booking/my_bookings.html", {"bookings": bookings})


@login_required
def ticket_receipt(request, pnr):
    booking = get_object_or_404(
        Booking.objects.select_related(
            "train", "train_class", "source_station", "destination_station", "user"
        ).prefetch_related("passengers"),
        pnr=pnr,
        user=request.user,
    )
    return render(request, "booking/ticket_receipt.html", {"booking": booking})


@login_required
@require_POST
@transaction.atomic
def cancel_ticket(request, pnr):
    booking = get_object_or_404(
        Booking.objects.select_for_update(),
        pnr=pnr,
        user=request.user,
    )

    if booking.status == "CANCELLED":
        messages.info(request, "Yeh ticket pehle se cancelled hai.")
        return redirect("booking:ticket_receipt", pnr=booking.pnr)

    passengers_qs = Passenger.objects.select_for_update().filter(booking=booking)
    passenger_count = passengers_qs.exclude(status="CAN").count()

    booking.status = "CANCELLED"
    booking.save(update_fields=["status"])
    passengers_qs.update(status="CAN", seat_number=None)

    locked_class = TrainClass.objects.select_for_update().get(pk=booking.train_class_id)
    locked_class.available_seats = min(
        locked_class.available_seats + passenger_count,
        locked_class.total_seats,
    )
    locked_class.save(update_fields=["available_seats"])

    messages.success(request, f"PNR {booking.pnr} successfully cancel ho gaya.")
    return redirect("booking:my_bookings")


def _style_auth_form(form):
    for field in form.fields.values():
        existing_class = field.widget.attrs.get("class", "")
        if "form-control" not in existing_class:
            field.widget.attrs["class"] = f"{existing_class} form-control".strip()
    return form


def register_view(request):
    if request.user.is_authenticated:
        return redirect("booking:home")

    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account ban gaya aur aap login ho chuke hain.")
            return redirect("booking:home")
    else:
        form = UserCreationForm()

    _style_auth_form(form)
    return render(
        request,
        "booking/auth.html",
        {
            "form": form,
            "title": "Register",
            "subtitle": "Naya account banayein",
            "button_text": "Register",
            "mode": "register",
        },
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("booking:home")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next") or ""
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                messages.success(request, f"Welcome back, {user.username}!")
                return redirect(next_url)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect("booking:home")
    else:
        form = AuthenticationForm(request)

    _style_auth_form(form)
    return render(
        request,
        "booking/auth.html",
        {
            "form": form,
            "title": "Login",
            "subtitle": "Apne account mein sign in karein",
            "button_text": "Login",
            "mode": "login",
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "Aap logout ho chuke hain.")
    return redirect("booking:home")