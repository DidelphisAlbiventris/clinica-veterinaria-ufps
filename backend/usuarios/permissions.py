from rest_framework.permissions import BasePermission


class IsOwnerOrReadOnly(BasePermission):
    """Nombre histórico: ahora toda operación requiere identidad y autoría."""
    message = "No tienes permiso para realizar esta operación."

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        return (
            request.user.is_authenticated and obj.creado_por_id == request.user.pk
        )
