"""Autentikasi dua faktor (2FA) berbasis TOTP (Google Authenticator, dll.).

Secret TOTP disimpan TERENKRIPSI di DB (Fernet, kunci diturunkan dari SECRET_KEY).
Catatan: jika SECRET_KEY berubah, secret lama tak bisa didekripsi → user harus daftar ulang 2FA.
"""
import base64
import hashlib
from io import BytesIO

import pyotp
import qrcode
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Company


def _fernet():
    key = base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode()).digest())
    return Fernet(key)


def encrypt_secret(secret):
    return _fernet().encrypt(secret.encode()).decode()


def decrypt_secret(token):
    if not token:
        return ""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except (InvalidToken, Exception):
        return ""


def _qr_data_uri(uri):
    img = qrcode.make(uri)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _verify(stored_secret, code):
    """stored_secret = nilai terenkripsi dari DB; didekripsi lalu dicek TOTP."""
    plain = decrypt_secret(stored_secret)
    return bool(plain) and pyotp.TOTP(plain).verify(str(code).strip(), valid_window=1)


class TwoFactorVerifyThrottleMixin:
    """Batasi percobaan OTP untuk mencegah brute-force kode 6 digit."""

    throttle_scope = "otp"


class TwoFactorSetupView(APIView):
    """Mulai pendaftaran 2FA: buat secret (pending) + QR untuk dipindai."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.totp_enabled:
            return Response({"detail": "2FA sudah aktif."}, status=400)
        secret = pyotp.random_base32()
        user.totp_secret = encrypt_secret(secret)
        user.save(update_fields=["totp_secret"])
        company = Company.objects.first()
        issuer = company.name if company else "ERP"
        uri = pyotp.TOTP(secret).provisioning_uri(name=user.username, issuer_name=issuer)
        return Response({"secret": secret, "otpauth_url": uri, "qr": _qr_data_uri(uri)})


class TwoFactorVerifyView(TwoFactorVerifyThrottleMixin, APIView):
    """Konfirmasi kode dari aplikasi authenticator untuk mengaktifkan 2FA."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if not user.totp_secret:
            return Response({"detail": "Mulai setup 2FA terlebih dulu."}, status=400)
        if not _verify(user.totp_secret, request.data.get("code", "")):
            return Response({"detail": "Kode salah atau kedaluwarsa."}, status=400)
        user.totp_enabled = True
        user.save(update_fields=["totp_enabled"])
        return Response({"enabled": True})


class TwoFactorDisableView(TwoFactorVerifyThrottleMixin, APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.totp_enabled and not _verify(user.totp_secret, request.data.get("code", "")):
            return Response({"detail": "Masukkan kode 2FA yang benar untuk menonaktifkan."}, status=400)
        user.totp_enabled = False
        user.totp_secret = ""
        user.save(update_fields=["totp_enabled", "totp_secret"])
        return Response({"enabled": False})


class TwoFactorStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"enabled": request.user.totp_enabled})


class OTPRequired(Exception):
    pass


class TwoFactorTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Login: setelah password valid, minta OTP bila 2FA user aktif."""

    def validate(self, attrs):
        data = super().validate(attrs)  # validasi username/password (raise bila salah)
        user = self.user
        if user.totp_enabled:
            otp = str(self.initial_data.get("otp", "")).strip()
            if not otp:
                raise OTPRequired()
            if not _verify(user.totp_secret, otp):
                raise serializers.ValidationError({"detail": "Kode OTP salah."})
        return data


class TwoFactorTokenObtainPairView(TokenObtainPairView):
    serializer_class = TwoFactorTokenObtainPairSerializer
    throttle_scope = "login"  # rate-limit brute-force login (per IP)

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except OTPRequired:
            return Response(
                {"otp_required": True, "detail": "Kode OTP diperlukan."},
                status=400,
            )
        return Response(serializer.validated_data, status=200)
