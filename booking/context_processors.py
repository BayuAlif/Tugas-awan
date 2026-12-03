from .models import Booking


def sidebar(request):
    """Which sidebar item is active, and the pending badge for admins."""
    if not request.user.is_authenticated:
        return {}
    name = getattr(request.resolver_match, "url_name", "") or ""
    if name == "booking_create":
        section = "new"
    elif name.startswith("room"):
        section = "rooms"
    elif name.startswith("booking"):
        section = "bookings"
    else:
        section = name
    pending = Booking.objects.filter(status=Booking.Status.PENDING).count() if request.user.is_staff else 0
    return {"nav": section, "pending_count": pending}
