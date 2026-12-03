import datetime as dt

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from booking.models import Booking, Room

A, P, R = Booking.Status.APPROVED, Booking.Status.PENDING, Booking.Status.REJECTED

USERS = [
    # email, full name, password, is_staff
    ("admin@kampus.ac.id", "Admin BAAK", "admin12345", True),
    ("mahasiswa@kampus.ac.id", "Dimas Pratama", "mahasiswa123", False),
    ("rina.kusuma@kampus.ac.id", "Rina Kusuma", "mahasiswa123", False),
    ("salsabila@kampus.ac.id", "Salsabila Putri", "mahasiswa123", False),
    ("andi.wijaya@kampus.ac.id", "Andi Wijaya", "mahasiswa123", False),
]

ROOMS = [
    # code, name, building, floor, capacity, facilities, status
    ("GKU-101", "Ruang Kelas 101", "Gedung Kuliah Umum", 1, 40, "Proyektor, AC, Whiteboard", "available"),
    ("GKU-204", "Ruang Kelas 204", "Gedung Kuliah Umum", 2, 50, "Proyektor, AC, Sound system", "available"),
    ("GKU-310", "Ruang Diskusi 310", "Gedung Kuliah Umum", 3, 12, "TV 55 inch, AC, Whiteboard", "available"),
    ("LAB-K1", "Lab Komputer 1", "Gedung Teknik", 2, 36, "36 PC, Proyektor, AC", "available"),
    ("LAB-K2", "Lab Komputer 2", "Gedung Teknik", 2, 30, "30 PC, Proyektor, AC", "maintenance"),
    ("LAB-JK", "Lab Jaringan", "Gedung Teknik", 3, 24, "Rack server, Switch, Proyektor", "available"),
    ("SEM-A", "Ruang Seminar A", "Perpustakaan Pusat", 2, 80, "Proyektor, Mic wireless, AC", "available"),
    ("AULA-1", "Aula Utama", "Gedung Rektorat", 1, 300, "Panggung, Sound system, Proyektor, AC", "available"),
    ("RPT-03", "Ruang Rapat 3", "Gedung Rektorat", 3, 16, "Video conference, TV, AC", "available"),
]

BOOKINGS = [
    # room, user index, day offset from today, start, end, purpose, people, status
    ("GKU-204", 2, -6, "08:00", "10:30", "Kuliah pengganti Basis Data", 42, A),
    ("LAB-K1", 4, -5, "13:00", "15:00", "Praktikum Pemrograman Web", 34, A),
    ("SEM-A", 3, -5, "09:00", "12:00", "Seminar proposal skripsi gelombang 2", 30, A),
    ("RPT-03", 0, -4, "10:00", "11:30", "Rapat dosen prodi Informatika", 12, A),
    ("AULA-1", 3, -4, "18:00", "21:00", "Gladi bersih wisuda", 200, R),
    ("GKU-101", 1, -3, "15:30", "17:00", "Kelas tambahan Struktur Data", 28, A),
    ("LAB-JK", 4, -2, "09:00", "12:00", "Praktikum Jaringan Komputer", 22, A),
    ("GKU-310", 1, -2, "13:00", "14:30", "Diskusi kelompok PKM", 8, A),
    ("SEM-A", 2, -1, "13:00", "16:00", "Workshop UI/UX untuk maba", 70, A),
    ("GKU-204", 3, -1, "19:00", "21:00", "Latihan debat bahasa Inggris", 20, R),
    ("GKU-101", 2, 0, "08:00", "09:40", "Kuliah Kalkulus II kelas B", 38, A),
    ("LAB-K1", 4, 0, "10:00", "12:00", "Pelatihan Git untuk asisten lab", 20, A),
    ("AULA-1", 2, 0, "13:00", "16:00", "Talkshow karier alumni", 180, A),
    ("RPT-03", 1, 0, "13:00", "14:00", "Rapat koordinasi HIMA Informatika", 14, P),
    ("GKU-310", 3, 0, "15:00", "16:30", "Bimbingan skripsi kelompok", 6, P),
    ("SEM-A", 3, 1, "09:00", "11:00", "Sidang tugas akhir", 15, P),
    ("LAB-JK", 1, 1, "13:00", "16:00", "Persiapan lomba CTF", 12, P),
    ("GKU-204", 2, 2, "08:00", "10:00", "Ujian susulan Basis Data", 9, A),
    ("AULA-1", 4, 2, "08:00", "12:00", "Seminar nasional teknologi pendidikan", 250, P),
    ("GKU-101", 1, 3, "10:00", "12:00", "Kelas tambahan Struktur Data", 28, P),
    ("RPT-03", 3, 4, "09:00", "10:00", "Rapat panitia dies natalis", 15, R),
    ("LAB-K1", 4, 5, "08:00", "11:00", "Try out sertifikasi web developer", 30, P),
]


class Command(BaseCommand):
    help = "Reset rooms and bookings and fill them with demo data (dates relative to today)."

    @transaction.atomic
    def handle(self, *args, **options):
        users = []
        for email, name, password, staff in USERS:
            user, _ = User.objects.get_or_create(username=email, defaults={"email": email})
            user.email, user.first_name = email, name
            user.is_staff = user.is_superuser = staff
            user.set_password(password)
            user.save()
            users.append(user)

        Booking.objects.all().delete()
        Room.objects.all().delete()
        rooms = {}
        for code, name, building, floor, cap, facilities, status in ROOMS:
            rooms[code] = Room.objects.create(
                code=code, name=name, building=building, floor=floor,
                capacity=cap, facilities=facilities, status=status,
            )

        today = timezone.localdate()
        now = timezone.now()
        t = dt.time.fromisoformat
        for i, (code, u, offset, start, end, purpose, people, status) in enumerate(BOOKINGS):
            b = Booking.objects.create(
                room=rooms[code], user=users[u], date=today + dt.timedelta(days=offset),
                start_time=t(start), end_time=t(end), purpose=purpose, attendees=people, status=status,
            )
            # spread "requested at" times so Recent activity has a believable order
            Booking.objects.filter(pk=b.pk).update(created_at=now - dt.timedelta(hours=(len(BOOKINGS) - i) * 5))

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(users)} users, {len(rooms)} rooms, {len(BOOKINGS)} bookings.\n"
            "  admin    admin@kampus.ac.id / admin12345\n"
            "  student  mahasiswa@kampus.ac.id / mahasiswa123"
        ))
