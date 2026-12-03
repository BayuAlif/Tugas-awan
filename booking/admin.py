from django.contrib import admin

from .models import Booking, Room


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "building", "floor", "capacity", "status"]
    list_filter = ["status", "building"]
    search_fields = ["code", "name", "building"]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["id", "room", "user", "date", "start_time", "end_time", "status"]
    list_filter = ["status", "date", "room"]
    search_fields = ["purpose", "room__code", "user__email"]
