from django.conf import settings
from django.db import models


class Room(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        MAINTENANCE = "maintenance", "Maintenance"

    code = models.CharField("Room code", max_length=20, unique=True)
    name = models.CharField(max_length=100)
    building = models.CharField(max_length=100)
    floor = models.PositiveSmallIntegerField(default=1)
    capacity = models.PositiveIntegerField()
    facilities = models.CharField(max_length=255, blank=True, help_text="Separate with commas")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)

    class Meta:
        ordering = ["building", "code"]

    def __str__(self):
        return f"{self.code} · {self.name}"

    @property
    def facility_list(self):
        return [f.strip() for f in self.facilities.split(",") if f.strip()]

    @property
    def is_available(self):
        return self.status == self.Status.AVAILABLE


class BookingQuerySet(models.QuerySet):
    def active(self):
        """Bookings that hold a time slot (not rejected)."""
        return self.filter(status__in=[Booking.Status.PENDING, Booking.Status.APPROVED])

    def for_user(self, user):
        """Admins see everything, students only their own requests."""
        return self if user.is_staff else self.filter(user=user)


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="bookings")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    purpose = models.CharField(max_length=200)
    attendees = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = BookingQuerySet.as_manager()

    class Meta:
        ordering = ["-date", "start_time"]

    def __str__(self):
        return f"{self.code} {self.room.code} {self.date}"

    @property
    def code(self):
        return f"BK-{self.pk:04d}" if self.pk else "BK-new"
