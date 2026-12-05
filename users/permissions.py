from rest_framework import permissions


class IsCurrentUser(permissions.BasePermission):
    """Разрешает редактирование профиля только самому владельцу аккаунта."""

    def has_object_permission(self, request, view, obj):
        return obj == request.user
