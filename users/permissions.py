from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    message = "Vous n’avez pas la permission d’effectuer cette action."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and getattr(u, 'is_admin', False))
