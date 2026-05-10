from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    message = "Seuls les administrateurs peuvent effectuer cette action."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.role == 'ADMIN')


class IsPresident(BasePermission):
    message = "Seuls les présidents de centre peuvent effectuer cette action."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.role == 'PRESIDENT')
