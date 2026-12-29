from django.urls import path

from . import views

app_name = "booking"

urlpatterns = [
    path("", views.home, name="home"),
    path("trains/", views.train_list, name="train_list"),
    # Matches your requested /book/<int:class_id>/ route
    path("book/<int:train_id>/<int:class_id>/", views.book_ticket, name="book_ticket"),
    # Optional fallback if you also pass train_id in URLs:
    # path("book/<int:train_id>/<int:class_id>/", views.book_ticket, name="book_ticket_with_train"),
    path("pnr/", views.pnr_status, name="pnr_status"),
    path("my-bookings/", views.my_bookings, name="my_bookings"),
    path("ticket/<str:pnr>/", views.ticket_receipt, name="ticket_receipt"),
    path("cancel/<str:pnr>/", views.cancel_ticket, name="cancel_ticket"),
    # Auth routes
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
]