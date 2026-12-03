from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import FirebaseAuthentication
from .serializers import UsuarioActualSerializer


class UsuarioActualView(APIView):
    authentication_classes = [FirebaseAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Consultar el usuario autenticado",
        description="Requiere un ID token de Firebase de un usuario autenticado con Google.",
        responses={
            200: UsuarioActualSerializer,
            401: OpenApiResponse(description="Token ausente, inválido o usuario inactivo."),
            503: OpenApiResponse(description="Servicio de autenticación no disponible."),
        },
    )
    def get(self, request):
        return Response(UsuarioActualSerializer(request.user).data)
