import datetime as dt
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import BookingForm, LoginForm, RegisterForm, RoomForm
from .models import Booking, Room

ACTIVE = [Booking.Status.PENDING, Booking.Status.APPROVED]
HOUR_PX = 48  # height of one hour in the schedule timeline
DAY_START, DAY_END = 7, 21

TEAM_MEMBERS = [
    {"name": "Bayu Alif Aryo Wiputra", "nim": "103012430057", "initials": "BA"},
    {"name": "Ghifar Anshari Rabbani", "nim": "103012400003", "initials": "GA"},
    {"name": "Jean Yudistira Diva Waluyo", "nim": "103012400113", "initials": "JY"},
    {"name": "Mikael Eureka Anakotta", "nim": "103012400420", "initials": "ME"},
]


def staff_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, "Only admins can do that.")
            return redirect("dashboard")
        return view(request, *args, **kwargs)

    return wrapper


def _safe_back(request, fallback):
    target = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if target and url_has_allowed_host_and_scheme(target, {request.get_host()}, request.is_secure()):
        return redirect(target)
    return redirect(fallback)


# ---------------------------------------------------------------- auth

def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        if not form.cleaned_data["remember"]:
            request.session.set_expiry(0)  # end session when the browser closes
        messages.success(request, f"Welcome back, {form.user.first_name or form.user.email}.")
        nxt = request.GET.get("next")
        if nxt and url_has_allowed_host_and_scheme(nxt, {request.get_host()}, request.is_secure()):
            return redirect(nxt)
        return redirect("dashboard")
    return render(request, "auth/login.html", {"form": form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(request, f"Account created for {user.email}. You can log in now.")
        return redirect("login")
    return render(request, "auth/register.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You've been logged out.")
    return redirect("login")


def team_view(request):
    """Public group member profiles page (accessible both logged in and logged out)."""
    layout = "app.html" if request.user.is_authenticated else "public.html"
    return render(request, "team.html", {
        "layout": layout,
        "members": TEAM_MEMBERS,
    })


# ---------------------------------------------------------------- dashboard

@login_required
def dashboard(request):
    user = request.user
    today = timezone.localdate()
    mine = Booking.objects.for_user(user)

    rooms_total = Room.objects.count()
    rooms_free = Room.objects.filter(status=Room.Status.AVAILABLE).count()
    today_count = Booking.objects.active().filter(date=today).count()
    pending = mine.filter(status=Booking.Status.PENDING).count()
    approved_month = mine.filter(
        status=Booking.Status.APPROVED, date__year=today.year, date__month=today.month
    ).count()

    stats = [
        {"label": "Available rooms", "value": rooms_free, "icon": "door-open", "tone": "blue",
         "foot": f"of {rooms_total} rooms · {rooms_total - rooms_free} in maintenance"},
        {"label": "Bookings today", "value": today_count, "icon": "calendar", "tone": "blue",
         "foot": "across campus, approved + pending"},
        {"label": "Pending" if user.is_staff else "My pending", "value": pending, "icon": "clock", "tone": "amber",
         "foot": "need your review" if user.is_staff else "waiting for admin approval"},
        {"label": "Approved" if user.is_staff else "My approved", "value": approved_month, "icon": "circle-check",
         "tone": "green", "foot": f"in {today:%B %Y}"},
    ]

    # Campus-wide bookings per day, Monday..Sunday of the current week
    week_start = today - dt.timedelta(days=today.weekday())
    days = [week_start + dt.timedelta(days=i) for i in range(7)]
    per_day = dict(
        Booking.objects.active()
        .filter(date__range=(days[0], days[-1]))
        .values_list("date")
        .annotate(n=Count("id"))
        .order_by()
    )
    peak = max(per_day.values(), default=0) or 1
    chart = [
        {"day": d, "count": per_day.get(d, 0), "pct": round(per_day.get(d, 0) / peak * 100), "today": d == today}
        for d in days
    ]

    recent = mine.select_related("room", "user").order_by("-created_at")[:6]

    return render(request, "dashboard.html", {
        "today": today,
        "stats": stats,
        "chart": chart,
        "week_start": days[0],
        "week_end": days[-1],
        "week_total": sum(per_day.values()),
        "recent": recent,
    })


# ---------------------------------------------------------------- rooms

@login_required
def room_list(request):
    today = timezone.localdate()
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")

    rooms = Room.objects.annotate(
        today_count=Count("bookings", filter=Q(bookings__date=today, bookings__status__in=ACTIVE))
    )
    if q:
        rooms = rooms.filter(
            Q(code__icontains=q) | Q(name__icontains=q) | Q(building__icontains=q) | Q(facilities__icontains=q)
        )
    if status in Room.Status.values:
        rooms = rooms.filter(status=status)
    else:
        status = ""

    return render(request, "rooms/list.html", {
        "rooms": rooms,
        "q": q,
        "status": status,
        "statuses": Room.Status.choices,
        "form": RoomForm(auto_id="room_%s"),
        "today": today,
    })


def _save_room(request, form, verb):
    if form.is_valid():
        room = form.save()
        messages.success(request, f"{room.code} {verb}.")
    else:
        field, errors = next(iter(form.errors.items()))
        label = form.fields[field].label if field in form.fields else ""
        messages.error(request, f"Couldn't save room — {label}: {errors[0]}" if label else errors[0])
    return redirect("room_list")


@staff_required
@require_POST
def room_create(request):
    return _save_room(request, RoomForm(request.POST), "added")


@staff_required
@require_POST
def room_update(request, pk):
    room = get_object_or_404(Room, pk=pk)
    return _save_room(request, RoomForm(request.POST, instance=room), "updated")


@staff_required
@require_POST
def room_delete(request, pk):
    room = get_object_or_404(Room, pk=pk)
    code = room.code
    room.delete()
    messages.success(request, f"{code} deleted.")
    return redirect("room_list")


@login_required
def room_detail(request, pk):
    room = get_object_or_404(Room, pk=pk)
    today = timezone.localdate()
    try:
        date = parse_date(request.GET.get("date") or "") or today
    except ValueError:
        date = today

    def y(t):
        return (t.hour * 60 + t.minute - DAY_START * 60) * HOUR_PX // 60

    bookings = room.bookings.active().filter(date=date).select_related("user").order_by("start_time")
    blocks = []
    for b in bookings:
        top, bottom = y(b.start_time), y(b.end_time)
        blocks.append({"b": b, "top": top, "height": max(bottom - top, 22), "compact": bottom - top < 44})

    now_top = None
    if date == today:
        now = timezone.localtime().time()
        if dt.time(DAY_START) <= now <= dt.time(DAY_END):
            now_top = y(now)

    return render(request, "rooms/detail.html", {
        "room": room,
        "date": date,
        "today": today,
        "prev_day": date - dt.timedelta(days=1),
        "next_day": date + dt.timedelta(days=1),
        "blocks": blocks,
        "hours": [{"label": f"{h:02d}:00", "top": (h - DAY_START) * HOUR_PX} for h in range(DAY_START, DAY_END + 1)],
        "track_height": (DAY_END - DAY_START) * HOUR_PX,
        "now_top": now_top,
    })


# ---------------------------------------------------------------- bookings

@login_required
def booking_list(request):
    scope = Booking.objects.for_user(request.user)
    status = request.GET.get("status", "")
    q = request.GET.get("q", "").strip()

    counts = dict(scope.values_list("status").annotate(n=Count("id")).order_by())
    tabs = [{"key": "", "label": "All", "count": sum(counts.values())}] + [
        {"key": value, "label": label, "count": counts.get(value, 0)} for value, label in Booking.Status.choices
    ]

    bookings = scope.select_related("room", "user")
    if status in Booking.Status.values:
        bookings = bookings.filter(status=status)
    else:
        status = ""
    if q:
        bookings = bookings.filter(
            Q(purpose__icontains=q) | Q(room__code__icontains=q) | Q(room__name__icontains=q)
            | Q(user__first_name__icontains=q) | Q(user__email__icontains=q)
        )

    return render(request, "bookings/list.html", {
        "bookings": bookings.order_by("-date", "start_time"),
        "tabs": tabs,
        "status": status,
        "q": q,
    })


@login_required
def booking_create(request):
    initial = {
        "room": request.GET.get("room"),
        "date": request.GET.get("date") or timezone.localdate().isoformat(),
    }
    form = BookingForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        booking = form.save(commit=False)
        booking.user = request.user
        booking.save()
        messages.success(request, f"{booking.code} submitted for {booking.room.code}. Waiting for admin approval.")
        return redirect(f"{reverse('booking_list')}?status=pending")

    # Side panel: what is already taken in the chosen room on the chosen day
    side_room = side_date = None
    taken = []
    try:
        side_room = Room.objects.get(pk=int(form["room"].value()))
        side_date = dt.date.fromisoformat(str(form["date"].value()))
        taken = side_room.bookings.active().filter(date=side_date).select_related("user").order_by("start_time")
    except (TypeError, ValueError, Room.DoesNotExist):
        side_room = None

    return render(request, "bookings/form.html", {
        "form": form,
        "side_room": side_room,
        "side_date": side_date,
        "taken": taken,
    })


@login_required
@require_POST
def booking_action(request, pk, action):
    booking = get_object_or_404(Booking.objects.select_related("room"), pk=pk)
    user = request.user

    if action not in ("approve", "reject", "cancel"):
        raise Http404
    if booking.status != Booking.Status.PENDING:
        messages.error(request, f"{booking.code} is already {booking.get_status_display().lower()}.")
    elif action in ("approve", "reject") and not user.is_staff:
        messages.error(request, "Only admins can approve or reject bookings.")
    elif action == "approve":
        clash = (
            Booking.objects.filter(
                room=booking.room, date=booking.date, status=Booking.Status.APPROVED,
                start_time__lt=booking.end_time, end_time__gt=booking.start_time,
            )
            .exclude(pk=booking.pk)
            .first()
        )
        if clash:
            messages.error(request, f"Can't approve {booking.code}: it overlaps {clash.code} "
                                    f"({clash.start_time:%H:%M}–{clash.end_time:%H:%M}).")
        else:
            booking.status = Booking.Status.APPROVED
            booking.save(update_fields=["status"])
            messages.success(request, f"{booking.code} approved — {booking.room.code} reserved "
                                      f"{booking.date:%d %b}, {booking.start_time:%H:%M}–{booking.end_time:%H:%M}.")
    elif action == "reject":
        booking.status = Booking.Status.REJECTED
        booking.save(update_fields=["status"])
        messages.success(request, f"{booking.code} rejected.")
    else:  # cancel
        if booking.user_id != user.id and not user.is_staff:
            messages.error(request, "You can only cancel your own bookings.")
        else:
            code = booking.code
            booking.delete()
            messages.success(request, f"{code} cancelled.")

    return _safe_back(request, "booking_list")
