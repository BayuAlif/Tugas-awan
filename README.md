# RoomBook — Campus Room Booking System

Web sederhana untuk peminjaman ruangan kampus. Frontend dan backend pakai Django (template + MySQL/MariaDB dari XAMPP), tanpa framework JS.

## Cara menjalankan

1. Buka **XAMPP Control Panel**, lalu Start **Apache** dan **MySQL**.
2. Jalankan:

```bash
.venv\Scripts\python.exe manage.py runserver
```

3. Buka http://127.0.0.1:8000
4. Data bisa dilihat di phpMyAdmin: http://localhost/phpmyadmin → database `roombook`

### Setup dari awal (laptop lain)

```bash
# buat database di phpMyAdmin: roombook, collation utf8mb4_unicode_ci
uv venv .venv
uv pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py seed     # data contoh, tanggal relatif ke hari ini
.venv\Scripts\python.exe manage.py runserver
```

Koneksi database ada di `roombook/settings.py` (default XAMPP: user `root`, tanpa password).
Kalau MySQL-mu pakai password, set dulu `$env:DB_PASSWORD="passwordmu"` di PowerShell sebelum `runserver`.

| Role | Email | Password |
|---|---|---|
| Admin | admin@kampus.ac.id | admin12345 |
| Mahasiswa | mahasiswa@kampus.ac.id | mahasiswa123 |

## Halaman

| URL | Halaman | Isi |
|---|---|---|
| `/login/` | Login | email + password, remember me |
| `/register/` | Register | nama, email, password, konfirmasi → kembali ke Login |
| `/` | Dashboard | 4 kartu statistik, grafik booking minggu ini, recent activity |
| `/rooms/` | Rooms | kartu ruangan, search, filter status; admin: tambah/edit/hapus lewat modal |
| `/rooms/<id>/` | Check schedule | timeline 07:00–21:00 per tanggal, garis merah = jam sekarang |
| `/bookings/new/` | New booking | form + daftar jam yang sudah terisi di ruangan itu |
| `/bookings/` | Bookings | tabel dengan tab All/Pending/Approved/Rejected; admin approve/reject, mahasiswa cancel |
| `/admin/` | Django admin | khusus admin |

Validasi booking: tanggal tidak boleh lewat, jam 07:00–21:00, jumlah orang ≤ kapasitas, ruangan maintenance tidak bisa dipilih, dan jadwal tidak boleh bentrok dengan booking pending/approved lain.

## Tabel desain (Tugas 11 — high-fidelity)

| Component | Answer |
|---|---|
| Main & secondary color | Main: biru `#2563EB` (tombol, tab aktif, menu aktif). Secondary: abu gelap `#0F172A` (teks), latar `#F8FAFC` |
| Status colors | Hijau `#16A34A` (Available/Approved), oranye `#F59E0B` (Maintenance/Pending), merah `#DC2626` (Rejected/Delete) |
| Main & secondary font | Main: Inter (judul dan teks). Secondary: Roboto Mono (kode ruangan, ID booking, jam) |
| Navigation flow per use case | **Booking ruangan:** Login → Dashboard → Rooms → Schedule → New booking → Submit → Bookings. **Approve booking (admin):** Login → Dashboard → Bookings → Approve/Reject. **Kelola ruangan (admin):** Rooms → Add/Edit/Delete. **Daftar akun:** Register → Login |
| Reusable elements | Button, room card, search bar, status badge, navbar + sidebar, data table, form modal, date-time picker, toast notification, confirm dialog |
| Icons | Lucide (inline SVG, `booking/templatetags/ui.py`) |

## Struktur

```
roombook/            settings & url utama
booking/
  models.py          Room, Booking
  forms.py           Login, Register, Room, Booking (+ validasi bentrok jadwal)
  views.py           semua halaman
  templatetags/ui.py {% icon %} dan |initials
  management/commands/seed.py   data contoh
templates/           base, app (navbar+sidebar), auth/, rooms/, bookings/, partials/
static/css/app.css   semua style (warna & font di :root)
static/js/app.js     toast, modal, confirm dialog
```
