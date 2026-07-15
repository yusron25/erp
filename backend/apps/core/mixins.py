"""Mixin pencatatan audit untuk ViewSet (siapa membuat/mengubah/menghapus/posting)."""


class AuditLogMixin:
    def _audit(self, action, instance, changes=None):
        from apps.core.models import AuditLog

        user = getattr(self.request, "user", None)
        AuditLog.objects.create(
            user=user if (user and user.is_authenticated) else None,
            action=action,
            model_name=instance.__class__.__name__,
            object_id=str(getattr(instance, "pk", "") or ""),
            changes=changes or {},
        )

    SENSITIVE_KEYS = {"password", "totp_secret", "otp", "code", "secret", "token"}

    def _changes(self, serializer):
        """Ambil field skalar dari validated_data (lewati list/nested) agar aman untuk JSON.
        Field sensitif (password/secret/dll.) di-redaksi agar tidak bocor ke audit log."""
        out = {}
        for key, value in getattr(serializer, "validated_data", {}).items():
            if key in self.SENSITIVE_KEYS:
                out[key] = "***"
            elif isinstance(value, (str, int, float, bool)) or value is None:
                out[key] = value
            elif isinstance(value, (list, dict)):
                continue
            else:
                out[key] = str(value)
        return out

    def perform_create(self, serializer):
        instance = serializer.save()
        self._audit("create", instance, self._changes(serializer))

    def perform_update(self, serializer):
        instance = serializer.save()
        self._audit("update", instance, self._changes(serializer))

    def perform_destroy(self, instance):
        self._audit("delete", instance)
        instance.delete()
