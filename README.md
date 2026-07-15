# ERP Internal

[![CI](https://github.com/yusron25/erp/actions/workflows/ci.yml/badge.svg)](https://github.com/yusron25/erp/actions/workflows/ci.yml)

Sistem ERP ringkas untuk satu perusahaan (on-premise) dengan 6 modul:
**Accounting · Invoicing · Purchasing · Tax · Fleet · Employee**.
Dibangun di atas fondasi akuntansi double-entry — sederhana, modern, mudah dioperasikan.

## Tech Stack

| Lapisan   | Teknologi                                            |
|-----------|------------------------------------------------------|
| Backend   | Django 5 + Django REST Framework, JWT (SimpleJWT)    |
| Frontend  | React 18 + TypeScript + Vite + **Mantine**           |
| Database  | PostgreSQL 16                                        |
| Async     | Celery + Redis                                       |
| Deploy    | Docker Compose + Nginx (on-premise)                  |

## Struktur

```
erp-apps/
├── backend/            # Django (config + apps per modul)
│   ├── config/         # settings, urls, celery, wsgi/asgi
│   └── apps/
│       ├── core/       # master data: company, user/RBAC, partner, product, UoM, tax code, audit log
│       ├── accounting/ # CoA, jurnal, buku besar, bank, laporan
│       ├── sales/      # sales order / penawaran → jadikan faktur
│       ├── invoicing/  # faktur penjualan, pembayaran (AR)
│       ├── purchasing/ # PO, tagihan pemasok (AP)
│       ├── inventory/  # gudang & mutasi stok (on-hand)
│       ├── tax/        # PPN, PPh, faktur pajak, e-Faktur
│       ├── fleet/      # kendaraan, servis, BBM, dokumen
│       └── employee/   # karyawan, departemen, reimbursement
├── frontend/           # React + Mantine (SPA)
├── deploy/             # catatan deployment
└── docker-compose.yml
```

> **Konvensi penting:** entitas milik perusahaan mewarisi `CompanyOwnedModel`
> (di `apps/core/models.py`). Modul Invoicing/Purchasing/Fleet/Employee tidak
> menyimpan saldo sendiri — mereka memposting **jurnal** ke modul Accounting.
> FK antar-modul memakai *lazy string reference* untuk menghindari import melingkar.

---

## Menjalankan dengan Docker (disarankan)

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec backend python manage.py seed_initial   # company + admin + UoM + tax code
docker compose exec backend python manage.py seed_coa       # Chart of Accounts Indonesia
```

- Aplikasi : http://localhost
- Admin    : http://localhost/admin/
- API docs : http://localhost/api/docs/
- Login default: **admin / admin123**

---

## Pengembangan Lokal (tanpa Docker)

Butuh: Python 3.12+, Node 20+, PostgreSQL berjalan di localhost (atau sesuaikan `DATABASE_URL`).

### Backend
```bash
cd backend
python -m venv .venv
. .venv/Scripts/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python manage.py makemigrations
python manage.py migrate
python manage.py seed_initial
python manage.py seed_coa
python manage.py runserver       # http://localhost:8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173 (proxy /api -> :8000)
```

---

## API

REST di bawah `/api/v1/`. Autentikasi JWT:

| Endpoint                    | Keterangan                |
|-----------------------------|---------------------------|
| `POST /api/v1/auth/login/`  | dapatkan access + refresh |
| `POST /api/v1/auth/refresh/`| perpanjang access token   |
| `GET  /api/v1/auth/me/`     | profil user login         |
| `GET  /api/v1/partners/`    | contoh resource master    |
| `GET  /api/v1/accounting/accounts/` | Chart of Accounts |
| `GET  /api/v1/invoicing/sales-invoices/` | faktur penjualan |

Dokumentasi lengkap & interaktif: **`/api/docs/`** (Swagger UI via drf-spectacular).

---

## Roadmap

| Fase | Cakupan                                  | Status   |
|------|------------------------------------------|----------|
| 0    | Fondasi: auth, RBAC, master data, UI shell | ✅ selesai |
| 1    | Accounting core (CoA, jurnal, laporan)   | ✅ selesai |
| 2    | Invoicing + Purchasing (AR/AP)           | ✅ selesai |
| 3    | Tax (PPN, PPh, e-Faktur)                 | ✅ selesai |
| 4    | Fleet                                    | ✅ selesai |
| 5    | Employee                                 | ✅ selesai |
| 6    | Polish, hardening, go-live (dashboard riil ✅) | 🔄 berjalan |

**Fase 1 (Accounting core) — sudah fungsional:**
- Bagan Akun (CRUD) — 6 akun grup + 25 akun postable (template Indonesia).
- Jurnal double-entry: input multi-baris dengan validasi balance, simpan draft,
  **posting** (auto-nomor `JV/YYYY/NNNN`) & batal posting. Jurnal terposting terkunci.
- Laporan dari jurnal terposting: **Neraca Saldo, Buku Besar, Laba Rugi, Neraca**
  (dengan filter tanggal). Endpoint: `/api/v1/accounting/reports/...`.

**Fase 2 (Invoicing + Purchasing) — sudah fungsional:**
- **Invoicing**: faktur penjualan (baris + auto-hitung subtotal/PPN/total), **posting**
  (auto-nomor `INV/YYYY/NNNN`) → jurnal otomatis **Dr Piutang / Cr Pendapatan / Cr PPN Keluaran**;
  aksi **pembayaran** → jurnal **Dr Kas-Bank / Cr Piutang**; laporan **Umur Piutang (AR aging)**.
- **Purchasing**: tagihan pembelian, posting (`BILL/YYYY/NNNN`) → jurnal **Dr Beban / Dr PPN
  Masukan / Cr Hutang**; pembayaran → **Dr Hutang / Cr Kas-Bank**; laporan **Umur Hutang (AP aging)**.
- Posting memakai layanan bersama `apps/accounting/services.py` (resolusi akun + buat jurnal terposting).

**Fase 3 (Tax) — sudah fungsional:**
- **Faktur Pajak**: generate otomatis dari faktur/tagihan terposting ber-PPN (idempotent,
  tidak menduplikasi), keluaran & masukan, isi nomor faktur pajak + status.
- **Ekspor e-Faktur**: unduh CSV Faktur Pajak Keluaran (format dasar — perlu dipetakan ke
  template resmi e-Faktur/Coretax DJP terkini sebelum diunggah; skema DJP dapat berubah).
- **PPh**: Bukti Potong (PPh 21/22/23/4(2)/26) dengan auto-hitung nilai & auto-nomor `BP/YYYY/NNNN`.
- **Rekap SPT**: SPT Masa PPN (Keluaran − Masukan = kurang/lebih bayar) & rekap PPh per jenis.
- Endpoint: `/api/v1/tax/faktur-pajak/generate/`, `/api/v1/tax/reports/{ppn,pph}-recap/`,
  `/api/v1/tax/efaktur/export-csv/`.

> **Catatan akuntansi:** PPh belum di-posting ke jurnal (entri pemotongan saat pembayaran)
> — masih sebagai dokumentasi/laporan pajak. Bisa diintegrasikan ke jurnal sebagai penyempurnaan.

**Fase 4 (Fleet) — sudah fungsional:**
- **Kendaraan** (CRUD), **Dokumen** STNK/KIR/asuransi/pajak (CRUD) dengan indikator masa berlaku.
- **Reminder** dokumen kedaluwarsa / akan kedaluwarsa (`/api/v1/fleet/reports/document-expiry/`).
- **Servis** (maintenance) dengan aksi **posting → jurnal** (Dr Beban Kendaraan / Cr Kas-Bank), **BBM** (fuel log).
- **Ringkasan biaya per kendaraan** (servis + BBM) (`/api/v1/fleet/reports/vehicle-costs/`).

**Fase 5 (Employee) — sudah fungsional:**
- **Karyawan** (CRUD), **Departemen** & **Jabatan** (CRUD).
- **Reimbursement** dengan aksi **bayar & posting → jurnal** (Dr Beban Operasional / Cr Kas-Bank), status draft→paid.
- Integrasi: karyawan dapat dipilih sebagai **driver** di modul Fleet.

**Semua 6 modul inti (Fase 0–5) selesai.** Fase 6 (hardening/go-live) sedang berjalan:
- ✅ **Dashboard data riil** — KPI (kas/bank, AR, AP, faktur jatuh tempo, dokumen fleet,
  PPN bulan ini) dari `/api/v1/dashboard/summary/`.
- ✅ **Dokumen PDF** (ReportLab, pure-Python) — cetak **Faktur Penjualan**
  (`/api/v1/invoicing/sales-invoices/{id}/pdf/`) & **Bukti Potong PPh**
  (`/api/v1/tax/withholding-taxes/{id}/pdf/`), lengkap dengan terbilang. Tombol cetak 🖨️ di UI.
- ✅ **Audit log** — otomatis mencatat create/update/delete/posting/bayar (siapa, kapan, apa)
  pada transaksi & master penting (secret di-redaksi). Menu **Log Audit** (`/api/v1/audit-logs/`).
- ✅ **Backup database** — `python manage.py backup_db` (pg_dump → file .sql bertimestamp).
- ✅ **RBAC** — peran (admin/accountant/staff/viewer) ditegakkan per-endpoint
  (`apps/core/permissions.py`); viewer read-only, akuntansi/pajak khusus admin+accountant,
  manajemen user khusus admin. Menu disembunyikan sesuai peran.
- ✅ **2FA (TOTP)** — autentikator (Google Authenticator dll.); aktifkan di **Pengaturan**,
  wajib saat login bila aktif. Endpoint `/api/v1/auth/2fa/*`.
- ✅ **Laporan Kustom** — report builder (pilih sumber, kelompokkan, rentang tanggal, ekspor CSV)
  di menu **Laporan Kustom** (`/api/v1/reports/custom/`).
- ✅ **Security hardening & stress test** — lihat bagian di bawah.
- ⏳ Validasi e-Faktur Coretax (pemetaan ke template DJP resmi).

## Keamanan & Performa

Audit keamanan (multi-dimensi + verifikasi adversarial) dilakukan; perbaikan yang **sudah diterapkan**:
- **Rate limiting** login & OTP (`10/min`, DRF ScopedRateThrottle) — cegah brute-force.
- **SECRET_KEY gagal-cepat** saat `DEBUG=False` (tanpa kunci → server menolak start; docker-compose
  mewajibkan var). **DEBUG default `False`**.
- **Immutability ledger**: endpoint baris (`journal-lines`, `invoice-lines`, `bill-lines`) kini
  **read-only** — baris hanya lewat dokumen induk, kunci dokumen terposting tak bisa dilewati.
- **Anti mass-assignment**: `journal_entry`, `status`, `number`, dan tautan sumber di-`read_only`.
- **Audit log meredaksi** field sensitif (password/secret/otp → `***`).
- **CORS credentials dimatikan** (JWT via header), header keamanan (`X-Frame-Options: DENY`,
  `nosniff`), dan proteksi HTTPS opsional via `USE_HTTPS=True` (HSTS, cookie secure, SSL redirect).
- `gunicorn` → 23.0.0 (CVE-2024-6827).

Hardening lanjutan yang **juga sudah diterapkan**:
- **TOTP secret dienkripsi at-rest** (Fernet, kunci dari SECRET_KEY) — bukan lagi plaintext.
- **Validasi file upload** (maks 5 MB + whitelist ekstensi) pada logo & file e-Faktur.
- **Dependensi di-upgrade**: Django 5.0.6 → **5.0.14** (patch keamanan 5.0.x), DRF → 3.15.2.
- Peringatan otomatis saat `seed_initial` bila password admin masih default.

**Sisa (operasional, keputusan Anda):**
- Ganti password admin default (`admin/admin123`) setelah go-live — lewat menu **Pengguna** atau `ADMIN_PASSWORD` di `.env`.
- Perbarui dependensi ke rilis patch keamanan terbaru secara berkala.

**Stress test** (dev server `runserver`, konkuren 20): **0 error** di semua endpoint; p95 ~260–450ms
untuk sebagian besar; terlambat: `GET /invoicing/sales-invoices/` (p95 ~700ms, serialisasi nested)
dan `POST /auth/login/` (~640ms, hashing password — wajar). Catatan: produksi memakai Gunicorn
(beberapa worker) sehingga throughput jauh lebih tinggi.

### Backup database
```bash
# pg_dump harus ada di PATH (mis. C:\Program Files\PostgreSQL\17\bin)
cd backend
python manage.py backup_db                       # → backend/backups/erp_<db>_<timestamp>.sql
python manage.py backup_db --output-dir D:/backups
```
Jadwalkan otomatis:
- **Windows**: Task Scheduler → buat task harian yang menjalankan perintah di atas.
- **Linux/cron**: `0 1 * * * cd /path/backend && .venv/bin/python manage.py backup_db`

Restore: `psql -h localhost -p 5433 -U postgres -d erp -f namafile.sql`

## Kontrol Bisnis (credit & compliance)
- **Kontrol Kredit Pelanggan** — sales tidak bisa membuat Sales Order / Faktur Penjualan untuk
  pelanggan yang **melewati batas kredit** (`Partner.credit_limit`, 0 = tanpa batas) atau **memiliki
  faktur jatuh tempo yang belum dibayar**. Ditegakkan di backend (create SO/faktur + saat posting),
  jadi tidak bisa dilewati lewat UI. Pelanggan yang diblokir otomatis **dinonaktifkan di dropdown**
  penjualan beserta alasannya. Endpoint: `/api/v1/invoicing/reports/customer-credit/`.
- **Kepatuhan Dokumen Pemasok** — purchasing hanya bisa memilih pemasok yang **dokumennya lengkap
  & masih berlaku**. Dokumen wajib: NPWP, NIB, PKP, CDOB (`apps/purchasing/models.py VendorDocument`,
  ada `expiry_date`). Vendor tak patuh diblokir saat membuat Tagihan/PO dan dinonaktifkan di dropdown.
  Kelola di **Purchasing → Dokumen Vendor**. Endpoint: `/api/v1/purchasing/reports/vendor-compliance/`.

## Modul tambahan (di luar 6 modul awal)
- **Sales** — Sales Order/Penawaran (baris + auto-total), aksi **Konfirmasi** (auto-nomor `SO/YYYY/NNNN`)
  lalu **Jadikan Faktur** → membuat Faktur Penjualan (draft) di Invoicing untuk diposting.
- **Inventaris/Gudang** — master **Gudang** (dengan flag **gudang default**), **Mutasi Stok** (Masuk/Keluar),
  dan laporan **Stok (on-hand)** per produk/gudang. Endpoint: `/api/v1/sales/sales-orders/`,
  `/api/v1/inventory/{warehouses,stock-moves}/`, `/api/v1/inventory/reports/on-hand/`.
- **Integrasi stok otomatis**: posting **Faktur Penjualan** → stok **keluar**, posting **Tagihan Pembelian**
  → stok **masuk**, dari **gudang default**, hanya untuk produk jenis *barang* (jasa diabaikan). Mutasi
  manual tetap bisa untuk penyesuaian/transfer.

## Catatan operasional (pengembangan lokal)
Dev-server Django (`runserver`) memakai auto-reload (StatReloader) yang kadang berhenti
saat banyak file disimpan beruntun. Jika backend berhenti merespons, jalankan ulang
`python manage.py runserver`. (Tidak terjadi di mode produksi dengan Gunicorn.)
