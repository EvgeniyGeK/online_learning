from rest_framework import permissions




class IsModer(permissions.BasePermission):
        """Проверяет, входит ли пользователь в группу модераторов."""

        def has_permission(self, request, view):
            return request.user.groups.filter(name='moderators').exists()

        def has_object_permission(self, request, view, obj):
            return self.has_permission(request, view)


class IsOwner(permissions.BasePermission):
    """Проверяет, является ли текущий пользователь владельцем объекта (курса или урока)."""

    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user


class IsCurrentUser(permissions.BasePermission):
    """Проверяет, редактирует или удаляет ли пользователь свой собственный профиль."""

    def has_object_permission(self, request, view, obj):
        return obj == request.user
