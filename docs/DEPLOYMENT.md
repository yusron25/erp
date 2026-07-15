# Panduan Deployment Produksi — ERP

Panduan menaikkan ERP ke produksi (on-premise) memakai **Docker Compose**.
Stack: PostgreSQL 16 · Redis · Django+Gunicorn · Celery worker+beat · Nginx (SPA + reverse proxy, satu origin).

> Ikuti urutan bagian di bawah. Item bertanda **WAJIB** memblokir go-live.

---

## 0. Prasyarat server
- Linux (disarankan) atau Windows Server dengan **Docker** + **Docker Compose v2**.
- RAM ≥ 4 GB, disk cukup untuk DB + backup.
- Akses jaringan LAN ke klien; port **80/443** terbuka (443 bila HTTPS).

---

## 1. WAJIB — Konfigurasi `.env`
```bash
cp .env.example .env
```
Isi minimal berikut:

| Variabel | Nilai produksi | Catatan |
|---|---|---|
| `DJANGO_SECRET_KEY` | acak 50+ karakter | `python -c "import secrets;print(secrets.token_urlsafe(50))"`. **Set sekali, JANGAN diganti** — secret 2FA (TOTP) dienkripsi darinya; rotasi = semua 2FA rusak. |
| `DEBUG` | `False` | jangan `True` di produksi |
| `ALLOWED_HOSTS` | domain/IP asli, mis. `erp.local,192.168.1.10` | bukan `*` |
| `USE_HTTPS` | `True` | mengaktifkan HSTS, cookie secure, redirect SSL, header proxy |
| `POSTGRES_PASSWORD` | password kuat | jangan `erp` |
| `POSTGRES_USER`/`POSTGRES_DB` | sesuai kebutuhan | |
| `CORS_ALLOWED_ORIGINS` | domain aplikasi | tidak kritis (satu origin lewat Nginx) |
| `ADMIN_PASSWORD` | password kuat | dipakai `seed_initial` saat pertama |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | SMTP Anda | opsional — untuk notifikasi email. Webhook/Telegram jalan tanpa ini. |
| `REQUIRED_VENDOR_DOCS` | mis. `NPWP,NIB,PKP,CDOB` | opsional — dokumen wajib pemasok |

`.env` **tidak** di-commit (sudah di `.gitignore`).

---

## 2. WAJIB — HTTPS/TLS
Opsi A — **LAN / self-signed**:
```bash
sh deploy/gen-selfsigned-cert.sh erp.local 192.168.1.10   # ganti host & IP server
```
Opsi B — **publik**: taruh `fullchain.pem` + `privkey.pem` (CA tepercaya / Let's Encrypt) di `deploy/certs/`.

Lalu deploy dengan override HTTPS (lihat langkah 3). Nginx melayani `:443` dan mengalihkan `:80 → :443`.
Tanpa HTTPS (sementara), lewati langkah ini dan pakai perintah dasar; **tapi HTTPS wajib untuk produksi**.

---

## 3. WAJIB — Deploy pertama (database KOSONG)
> **Jangan** memuat data demo/dummy ke produksi. DB volume baru = kosong; isi hanya seed asli.

```bash
# HTTP (uji awal):
docker compose up -d --build

# ATAU HTTPS (produksi, setelah sertifikat siap + USE_HTTPS=True):
docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build
```

Bootstrap skema + data awal (idempoten, satu langkah):
```bash
docker compose exec backend python manage.py bootstrap_prod
```
Menjalankan: `migrate` → `seed_coa` (Bagan Akun) → `seed_initial` (perusahaan+admin+UoM+pajak) → `seed_bpom_regions` (514 Kota/Kab BPOM).

Akses:
- Aplikasi : `https://<host>/`  ·  Admin Django : `/admin/`  ·  API docs : `/api/docs/`

---

## 4. WAJIB — Kredensial & data awal
1. **Login `admin`** dan **ganti password** (jangan biarkan `admin123`).
2. **Aktifkan 2FA** untuk admin & tim keuangan (menu Pengaturan → Keamanan).
3. Isi **master data ASLI**:
   - Profil **perusahaan** + NPWP (menu Pengaturan / admin).
   - **Produk**: harga, akun, untuk obat OOT isi **Kode Obat Jadi (BPOM)** + centang **OOT**.
   - **Mitra**: pilih **Kota/Kabupaten** (pelanggan & pemasok) untuk laporan BPOM.
   - **Gudang**, saldo/stok awal, daftar harga, dokumen pemasok.

---

## 5. WAJIB — Backup & pemulihan
Data keuangan & regulasi — backup adalah keharusan.

**Database (harian) + salin offsite:**
```bash
# contoh crontab host (crontab -e):
0 1 * * *  cd /opt/erp && docker compose exec -T db pg_dump -U erp erp | gzip > /backup/erp_$(date +\%F).sql.gz
```
**Media** (file e-Faktur, logo) — cadangkan volume `media`:
```bash
0 1 * * *  docker run --rm -v erp_media:/m -v /backup:/b alpine tar czf /b/media_$(date +\%F).tgz -C /m .
```
- Simpan minimal 14–30 hari, **salin ke lokasi/disk lain**.
- **Uji restore** minimal sekali (buat DB kosong → `gunzip -c ... | psql`).

---

## 6. Tugas terjadwal
Sudah otomatis lewat **Celery beat** (service `beat`):
- `notify_expiring_batches` — tiap hari 07:00 (alarm batch mendekati ED / OOT BPOM).
- `prune_notification_logs` — Senin 02:00 (bersihkan log > 90 hari).

Jadwal diatur di `config/settings.py` → `CELERY_BEAT_SCHEDULE`. Backup (langkah 5) dijalankan lewat **cron host** (bukan beat) karena butuh `pg_dump`.

Jalankan manual bila perlu:
```bash
docker compose exec backend python manage.py notify_expiring_batches --days 90
```

---

## 7. Hardening & tuning
- **Firewall**: buka hanya 80/443. Service `db`/`redis` tetap internal (tidak di-`ports`).
- **Gunicorn workers**: sesuaikan `--workers` (~`2×CPU+1`) di `backend/Dockerfile` / compose command.
- `restart: unless-stopped` pada service agar auto-restart.
- Rotasi & pantau log kontainer; sisihkan alarm error.
- Postgres: pertimbangkan tuning memori & retensi WAL.

---

## 8. Verifikasi sebelum go-live
```bash
# 0 peringatan keamanan (SECRET_KEY, HSTS, cookie secure, SSL redirect):
docker compose exec backend python manage.py check --deploy

docker compose ps          # semua service "healthy/up"
docker compose logs backend --tail=50
```
- Uji alur kritis: login+2FA, buat faktur (pilih batch), posting, cetak PDF, dan **unduh laporan BPOM PM/PY** lalu **coba unggah 1 bulan ke portal BPOM**.
- Validasi CSV e-Faktur terhadap template DJP Coretax (risiko yang perlu dikonfirmasi).

---

## 9. Update / rollback
```bash
git pull
docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build
docker compose exec backend python manage.py migrate    # migrasi baru
```
Rollback: `git checkout <tag-lama>` lalu rebuild; pulihkan DB dari backup bila migrasi perlu dibatalkan (uji di staging dulu).

---

## Ringkasan file deploy
| File | Peran |
|---|---|
| `docker-compose.yml` | stack dasar (HTTP) |
| `docker-compose.https.yml` | override TLS (:443 + mount sertifikat) |
| `.env` / `.env.example` | konfigurasi (rahasia) |
| `frontend/nginx.conf` / `nginx.https.conf` | Nginx HTTP / HTTPS |
| `deploy/gen-selfsigned-cert.sh` | buat sertifikat LAN |
| `manage.py bootstrap_prod` | seed DB produksi (idempoten) |
