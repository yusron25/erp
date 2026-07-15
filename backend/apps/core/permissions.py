from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import User

# Peran yang boleh menulis (create/update/delete/aksi POST) secara default.
WRITE_DEFAULT = {User.Role.ADMIN, User.Role.ACCOUNTANT, User.Role.STAFF}


class RoleBasedPermission(BasePermission):
    """
    RBAC global berbasis peran user:
      - admin   : akses penuh.
      - viewer  : hanya baca (metode SAFE).
      - baca    : semua user terautentikasi boleh, kecuali viewset menetapkan `read_roles`.
      - tulis   : peran user harus ada di `view.write_roles` (default WRITE_DEFAULT).

    ViewSet dapat mengatur atribut `read_roles` / `write_roles` (set/list peran).
    """

    message = "Anda tidak memiliki izin untuk aksi ini."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.role == User.Role.ADMIN:
            return True
        if request.method in SAFE_METHODS:
            read_roles = getattr(view, "read_roles", None)
            return True if read_roles is None else user.role in read_roles
        if user.role == User.Role.VIEWER:
            return False
        write_roles = getattr(view, "write_roles", WRITE_DEFAULT)
        return user.role in write_roles


class IsAdminRole(BasePermission):
    message = "Hanya administrator yang dapat mengakses ini."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.ADMIN)
