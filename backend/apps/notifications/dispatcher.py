"""Pengirim notifikasi: email, webhook generik, dan Telegram.

Memakai pustaka standar (urllib) — tanpa dependensi tambahan. Pengiriman
dijalankan di thread daemon agar tidak memblokir respons HTTP; setiap upaya
dicatat di NotificationLog.
"""
import json
import threading
import urllib.error
import urllib.request

TIMEOUT = 6


def _post_json(url, payload, headers=None):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 (URL dari admin, bukan input publik)
        return resp.status


def _send_email(config, title, message):
    from django.conf import settings
    from django.core.mail import send_mail

    raw = config.get("recipients") or ""
    recipients = [r.strip() for r in (raw.split(",") if isinstance(raw, str) else raw) if r and r.strip()]
    if not recipients:
        raise ValueError("Tidak ada penerima email.")
    send_mail(
        subject=title,
        message=message,
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
        recipient_list=recipients,
        fail_silently=False,
    )
    return f"email → {', '.join(recipients)}"


def _send_webhook(config, event, title, message):
    url = config.get("url")
    if not url:
        raise ValueError("URL webhook belum diatur.")
    _post_json(url, {"event": event, "title": title, "message": message})
    return f"webhook → {url}"


def _send_telegram(config, title, message):
    token = config.get("bot_token")
    chat_id = config.get("chat_id")
    if not token or not chat_id:
        raise ValueError("bot_token / chat_id Telegram belum lengkap.")
    text = f"*{title}*\n{message}" if title else message
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    _post_json(url, {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"})
    return "telegram terkirim"


def send_via_channel(channel, event, title, message):
    """Kirim lewat satu channel; kembalikan (ok: bool, detail: str)."""
    ct = channel.channel_type
    try:
        if ct == "email":
            detail = _send_email(channel.config or {}, title, message)
        elif ct == "webhook":
            detail = _send_webhook(channel.config or {}, event, title, message)
        elif ct == "telegram":
            detail = _send_telegram(channel.config or {}, title, message)
        else:
            return False, f"tipe channel tidak dikenal: {ct}"
        return True, detail
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError, OSError) as e:
        return False, str(e)[:400]
    except Exception as e:  # noqa: BLE001 — jangan sampai notifikasi menggagalkan aksi bisnis
        return False, f"{type(e).__name__}: {e}"[:400]


def log_attempt(channel, event, title, ok, detail):
    """Tulis NotificationLog dengan pemotongan sesuai batas kolom (cegah DataError)."""
    from .models import NotificationLog

    NotificationLog.objects.create(
        channel=channel, event=(event or "")[:40], title=(title or "")[:200],
        status="sent" if ok else "failed", detail=(detail or "")[:400],
    )


def _run(event, title, message, company_id):
    from .models import NotificationChannel

    qs = NotificationChannel.objects.filter(is_active=True)
    if company_id:
        qs = qs.filter(company_id=company_id)
    for channel in qs:
        if not channel.subscribes_to(event):
            continue
        # Isolasi tiap channel: kegagalan/log error satu channel tak menghentikan sisanya.
        try:
            ok, detail = send_via_channel(channel, event, title, message)
            log_attempt(channel, event, title, ok, detail)
        except Exception:  # noqa: BLE001
            pass


def _run_threaded(event, title, message, company_id):
    """Pembungkus untuk thread daemon: jalankan lalu tutup koneksi DB milik thread.

    close_old_connections HANYA dipanggil di jalur thread — memanggilnya di jalur
    sync akan menutup koneksi milik pemanggil (request/command) yang masih dipakai.
    """
    from django.db import close_old_connections

    try:
        _run(event, title, message, company_id)
    finally:
        close_old_connections()


def dispatch(event, title, message="", company=None, sync=False):
    """Kirim notifikasi untuk `event` ke semua channel aktif yang berlangganan.

    Dibungkus try/except & thread agar tidak pernah menggagalkan alur bisnis."""
    company_id = getattr(company, "id", None)
    if sync:
        _run(event, title, message, company_id)
        return
    try:
        t = threading.Thread(target=_run_threaded, args=(event, title, message, company_id), daemon=True)
        t.start()
    except Exception:  # noqa: BLE001
        pass
