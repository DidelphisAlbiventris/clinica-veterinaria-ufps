from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwnerOrReadOnly(BasePermission):
    message = "No tienes permiso para realizar esta operación."

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or bool(request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or (
            request.user.is_authenticated and obj.creado_por_id == request.user.pk
        )
