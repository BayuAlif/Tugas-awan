import datetime as dt

from django import forms
from django.contrib.auth import authenticate, password_validation
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Booking, Room

OPEN_AT = dt.time(7, 0)
CLOSE_AT = dt.time(21, 0)


class StyledMixin:
    """Give every text-like widget the shared .input class."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "input")


class LoginForm(StyledMixin, forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"placeholder": "name@email.com", "autocomplete": "email", "autofocus": True})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"placeholder": "Enter password", "autocomplete": "current-password"})
    )
    remember = forms.BooleanField(required=False, initial=True)

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        email, password = data.get("email"), data.get("password")
        if email and password:
            self.user = authenticate(self.request, username=email.lower(), password=password)
            if self.user is None:
                raise forms.ValidationError("Email or password is incorrect.")
        return data


class RegisterForm(StyledMixin, forms.Form):
    full_name = forms.CharField(
        label="Full name", max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "Your name", "autocomplete": "name", "autofocus": True}),
    )
    email = forms.EmailField(widget=forms.EmailInput(attrs={"placeholder": "name@email.com", "autocomplete": "email"}))
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"placeholder": "Min. 8 characters", "autocomplete": "new-password"}),
    )
    password2 = forms.CharField(
        label="Confirm password",
        widget=forms.PasswordInput(attrs={"placeholder": "Repeat password", "autocomplete": "new-password"}),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords don't match.")
        elif p1:
            probe = User(username=data.get("email", ""), email=data.get("email", ""), first_name=data.get("full_name", ""))
            try:
                password_validation.validate_password(p1, probe)
            except forms.ValidationError as e:
                self.add_error("password1", e)
        return data

    def save(self):
        d = self.cleaned_data
        return User.objects.create_user(
            username=d["email"], email=d["email"], password=d["password1"], first_name=d["full_name"].strip()
        )


class RoomForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Room
        fields = ["code", "name", "building", "floor", "capacity", "facilities", "status"]
        widgets = {
            "code": forms.TextInput(attrs={"placeholder": "GKU-101", "class": "input mono"}),
            "name": forms.TextInput(attrs={"placeholder": "Ruang Kelas 101"}),
            "building": forms.TextInput(attrs={"placeholder": "Gedung Kuliah Umum"}),
            "facilities": forms.TextInput(attrs={"placeholder": "Proyektor, AC, Whiteboard"}),
        }

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()


class BookingForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["room", "date", "start_time", "end_time", "attendees", "purpose"]
        labels = {"start_time": "Start", "end_time": "End", "attendees": "Number of people"}
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "end_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "attendees": forms.NumberInput(attrs={"min": 1}),
            "purpose": forms.TextInput(attrs={"placeholder": "e.g. Rapat koordinasi HIMA Informatika"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        room = self.fields["room"]
        room.queryset = Room.objects.filter(status=Room.Status.AVAILABLE)
        room.empty_label = "Choose a room"
        room.label_from_instance = lambda r: f"{r.code} — {r.name} ({r.capacity} seats)"
        self.fields["date"].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean(self):
        data = super().clean()
        room, date = data.get("room"), data.get("date")
        start, end, people = data.get("start_time"), data.get("end_time"), data.get("attendees")
        today = timezone.localdate()

        if date and date < today:
            self.add_error("date", "Pick today or a later date.")
        if start and end:
            if end <= start:
                self.add_error("end_time", "End must be after start.")
            elif start < OPEN_AT or end > CLOSE_AT:
                self.add_error(None, "Rooms can only be booked between 07:00 and 21:00.")
            elif date == today and start < timezone.localtime().time():
                self.add_error("start_time", "That time has already passed today.")
        if room and people and people > room.capacity:
            self.add_error("attendees", f"{room.code} fits {room.capacity} people.")

        if room and date and start and end and not self.errors:
            clash = (
                Booking.objects.active()
                .filter(room=room, date=date, start_time__lt=end, end_time__gt=start)
                .first()
            )
            if clash:
                self.add_error(
                    None,
                    f"{room.code} is already taken {clash.start_time:%H:%M}–{clash.end_time:%H:%M} "
                    f"that day ({clash.get_status_display().lower()}). Try another time or room.",
                )
        return data
