from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.mixins import AuditLogMixin
from apps.core.models import User

from .dispatcher import log_attempt, send_via_channel
from .models import EVENTS, NotificationChannel, NotificationLog
from .serializers import NotificationChannelSerializer, NotificationLogSerializer


class NotificationChannelViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = NotificationChannel.objects.all()
    serializer_class = NotificationChannelSerializer
    search_fields = ["name", "channel_type"]
    filterset_fields = ["company", "channel_type", "is_active"]
    # Konfigurasi notifikasi bersifat sensitif (token) → admin saja.
    read_roles = {User.Role.ADMIN}
    write_roles = {User.Role.ADMIN}

    @action(detail=True, methods=["post"], url_path="test")
    def test(self, request, pk=None):
        channel = self.get_object()
        ok, detail = send_via_channel(
            channel, "test", "Uji Notifikasi ERP",
            "Ini pesan uji dari sistem ERP. Bila Anda menerimanya, channel berfungsi.",
        )
        log_attempt(channel, "test", "Uji Notifikasi ERP", ok, detail)
        return Response({"ok": ok, "detail": detail}, status=200 if ok else 400)


class NotificationLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = NotificationLog.objects.select_related("channel").all()
    serializer_class = NotificationLogSerializer
    search_fields = ["event", "title", "detail"]
    filterset_fields = ["channel", "status", "event"]
    read_roles = {User.Role.ADMIN}


class NotificationEventsView(APIView):
    """Daftar event yang dapat dilanggan (untuk UI)."""

    def get(self, request):
        return Response({"events": [{"key": k, "label": v} for k, v in EVENTS.items()]})
