# Deployment (On-premise)

Deployment dijalankan dengan **Docker Compose** dari root repo (`docker-compose.yml`).

> **Panduan lengkap + checklist go-live: [`docs/DEPLOYMENT.md`](../docs/DEPLOYMENT.md).**
> Ringkasan di bawah untuk memulai cepat.

## Komponen

| Service    | Peran                                        | Port |
|------------|----------------------------------------------|------|
| `db`       | PostgreSQL 16                                | —    |
| `redis`    | Broker Celery                                | —    |
| `backend`  | Django + Gunicorn (migrate + collectstatic)  | 8000 (internal) |
| `worker`   | Celery worker (job async)                    | —    |
| `beat`     | Celery beat — penjadwal tugas berkala        | —    |
| `frontend` | Nginx — sajikan SPA + proxy `/api`, `/admin`, `/static`, `/media` ke backend | **80/443** |

Seluruh trafik masuk lewat container `frontend` (Nginx) di port 80, sehingga
frontend & backend tampil sebagai satu origin (tidak perlu CORS di produksi).
Konfigurasi Nginx ada di `frontend/nginx.conf`.

## Langkah

```bash
cp .env.example .env          # WAJIB: set SECRET_KEY kuat, DEBUG=False, ALLOWED_HOSTS, password DB, USE_HTTPS

# HTTP (uji):
docker compose up -d --build
# HTTPS (produksi): buat sertifikat dulu, lalu:
#   sh deploy/gen-selfsigned-cert.sh erp.local 192.168.1.10
#   docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build

# Bootstrap DB kosong (idempoten): migrate + seed_coa + seed_initial + seed_bpom_regions
docker compose exec backend python manage.py bootstrap_prod
```

> **Jangan** memuat data demo/dummy ke produksi — mulai dari DB kosong.

Akses:
- Aplikasi  : http://localhost (atau https://<host>)
- Admin      : /admin/
- API docs   : /api/docs/

## Backup

Backup database PostgreSQL secara berkala (wajib untuk on-premise):

```bash
docker compose exec db pg_dump -U erp erp > backup_$(date +%F).sql
```
