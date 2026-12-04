"""ViewSets de la clínica veterinaria."""

from django.db import IntegrityError, connection, transaction
from django.db.models import Case, CharField, F, ProtectedError, Value, When
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import (
    OpenApiExample, OpenApiParameter, OpenApiResponse, OpenApiTypes,
    extend_schema, extend_schema_view, inline_serializer,
)
from rest_framework import filters, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response

from usuarios.authentication import FirebaseAuthentication
from usuarios.permissions import IsOwnerOrReadOnly

from .filters import CitaFilter
from .models import Cita, Mascota, Propietario
from .serializers import (
    CitaRespuestaSerializer, CitaSerializer, MascotaRespuestaSerializer,
    MascotaSerializer, PropietarioSerializer,
)


ACCIONES_ESCRITURA_DETALLE = {"update", "partial_update", "destroy", "cancelar"}


class OrdenacionEstableFilter(filters.OrderingFilter):
    def get_ordering(self, request, queryset, view):
        orden = super().get_ordering(request, queryset, view)
        if orden and not any(campo.lstrip("-") == "id" for campo in orden):
            return (*orden, "id")
        return orden


def convertir_conflicto_integridad(error):
    """Traducir restricciones conocidas, incluso si PostgreSQL las difiere al commit."""
    causa = error.__cause__
    diagnostico = getattr(causa, "diag", None)
    restriccion = getattr(diagnostico, "constraint_name", None)
    sqlstate = getattr(causa, "sqlstate", getattr(causa, "pgcode", None))
    if sqlstate == "23503" and restriccion:
        for tabla, campo in (("veterinaria_cita", "mascota"),
                             ("veterinaria_mascota", "propietario")):
            if getattr(diagnostico, "table_name", None) != tabla:
                continue
            # Consultar nombres reales: PostgreSQL puede truncarlos a 63 caracteres.
            # Se ejecuta fuera del bloque atómico fallido, con la conexión recuperada.
            with connection.cursor() as cursor:
                restricciones = connection.introspection.get_constraints(cursor, tabla)
            conocida = restricciones.get(restriccion, {})
            if (conocida.get("columns") == [f"{campo}_id"]
                    and conocida.get("foreign_key") == (f"veterinaria_{campo}", "id")):
                raise ValidationError({campo: [
                    "El registro relacionado dejó de existir. Selecciona uno válido."
                ]}) from None
    if (sqlstate == "23505" and restriccion
            and restriccion.startswith("veterinaria_propietario_")
            and "documento" in restriccion):
        raise ValidationError({"documento": ["Ya existe un propietario con este documento."]}) from None
    if sqlstate == "23505" and restriccion == "unique_cita_programada_mascota_fecha":
        raise ValidationError({
            "fecha_hora": ["La mascota ya tiene una cita programada para esta fecha y hora."]
        }) from None
    raise error


EJEMPLOS_ENTRADA = {
    "Propietario": {"nombre": "Ana", "documento": "DOC-000001", "telefono": "+57 300 000 0001",
                    "correo": "ana@example.com"},
    "Mascota": {"nombre": "Luna", "especie": "gato", "raza": "", "fecha_nacimiento": "2022-05-18",
                "propietario": 1},
    "Cita": {"mascota": 2, "fecha_hora": "2026-12-15T14:30:00-05:00",
             "motivo": "Vacunación anual", "costo": "45000.00"},
}
EJEMPLOS_SALIDA = {
    "Propietario": {**EJEMPLOS_ENTRADA["Propietario"], "id": 1, "creado_por": 3, "creador_nombre": "Ana"},
    "Mascota": {**EJEMPLOS_ENTRADA["Mascota"], "id": 2, "propietario_nombre": "Ana",
                "creado_por": 3, "creador_nombre": "Ana"},
    "Cita": {**EJEMPLOS_ENTRADA["Cita"], "id": 5, "mascota_nombre": "Luna", "estado": "programada",
             "creado_por": 3, "creador_nombre": "Ana"},
}


def respuesta_error(codigo, descripcion, ejemplo):
    return OpenApiResponse(
        response=OpenApiTypes.OBJECT, description=descripcion,
        examples=[OpenApiExample(f"Error {codigo}", value=ejemplo, response_only=True)],
    )


def documentar_recurso(serializer):
    """Documentar las respuestas comunes del CRUD sin duplicar cada método."""
    salida = {MascotaSerializer: MascotaRespuestaSerializer,
              CitaSerializer: CitaRespuestaSerializer}.get(serializer, serializer)
    lectura = {
        400: respuesta_error(400, "Filtro o parámetro inválido.",
                             {"detail": "Comprueba los parámetros de la consulta."}),
        401: respuesta_error(401, "Token Firebase ausente o inválido.",
                             {"detail": "El token no es válido o la cuenta no está disponible."}),
        404: respuesta_error(404, "Recurso ajeno, inexistente o página inexistente.", {"detail": "No encontrado."}),
        503: respuesta_error(503, "Servicio de Firebase no disponible.",
                             {"detail": "El servicio de autenticación no está disponible. Inténtalo más tarde."}),
    }
    escritura = {
        **lectura,
        404: respuesta_error(404, "Recurso inexistente.", {"detail": "No encontrado."}),
        400: respuesta_error(400, "Datos inválidos, relación eliminada o conflicto de integridad.",
                             {"non_field_errors": ["Comprueba los datos de la solicitud."]}),
        403: respuesta_error(403, "El usuario no es el creador.",
                             {"detail": "No tienes permiso para realizar esta operación."}),
    }
    nombre = serializer.Meta.model.__name__
    ejemplos = [
        OpenApiExample("Petición", value=EJEMPLOS_ENTRADA[nombre], request_only=True,
                       description="Datos ficticios. Sustituye los IDs y utiliza una fecha futura al crear citas."),
        OpenApiExample("Recurso", value=EJEMPLOS_SALIDA[nombre], response_only=True,
                       status_codes=["200", "201"]),
    ]
    return extend_schema_view(
        list=extend_schema(
            auth=[{"firebaseBearer": []}],
            responses={200: salida(many=True), **lectura},
            examples=ejemplos,
        ),
        retrieve=extend_schema(
            auth=[{"firebaseBearer": []}],
            responses={200: salida, **lectura},
            examples=ejemplos,
        ),
        create=extend_schema(responses={201: salida, **escritura}, examples=ejemplos),
        update=extend_schema(responses={200: salida, **escritura}, examples=ejemplos),
        partial_update=extend_schema(responses={200: salida, **escritura}, examples=ejemplos),
        destroy=extend_schema(responses={204: OpenApiResponse(description="Eliminado; sin cuerpo."), **escritura}),
    )


class RecursoVeterinarioViewSet(viewsets.ModelViewSet):
    authentication_classes = [FirebaseAuthentication]
    permission_classes = [IsOwnerOrReadOnly]

    def perform_create(self, serializer):
        self.bloquear_relaciones(serializer)
        serializer.save(creado_por=self.request.user)

    def perform_update(self, serializer):
        self.bloquear_relaciones(serializer)
        serializer.save()

    def bloquear_relaciones(self, serializer):
        # KEY SHARE impide DELETE/cambios de PK hasta el commit y permite editar
        # campos descriptivos. Cada recurso tiene una sola relación editable.
        for campo in ("propietario", "mascota"):
            relacionado = serializer.validated_data.get(campo)
            if relacionado is None:
                continue
            tabla = connection.ops.quote_name(relacionado._meta.db_table)
            columna = connection.ops.quote_name(relacionado._meta.pk.column)
            with connection.cursor() as cursor:
                cursor.execute(
                    f"SELECT {columna} FROM {tabla} WHERE {columna} = %s FOR KEY SHARE",
                    [relacionado.pk],
                )
                if cursor.fetchone() is None:
                    raise ValidationError({campo: [
                        "El registro relacionado dejó de existir. Selecciona uno válido."
                    ]})

    def get_queryset(self):
        queryset = super().get_queryset()
        request = getattr(self, "request", None)
        if (getattr(self, "swagger_fake_view", False) or request is None
                or not request.user.is_authenticated):
            return queryset.none()
        if request.method in SAFE_METHODS:
            queryset = queryset.filter(creado_por=request.user)
        elif getattr(self, "action", None) not in ACCIONES_ESCRITURA_DETALLE:
            return queryset.none()

        if self.serializer_class is CitaSerializer:
            # Buscar por nombre ajeno también sería una filtración histórica.
            queryset = queryset.annotate(mascota_nombre_visible=Case(
                When(mascota__creado_por=request.user, then=F("mascota__nombre")),
                default=Value(""), output_field=CharField(),
            ))
        if getattr(self, "_bloquear_objeto", False):
            # Solo los handlers efectivos activan este indicador dentro de atomic.
            # Los formularios HTML y OPTIONS no adquieren bloqueos de escritura.
            if not connection.in_atomic_block:
                raise RuntimeError("La escritura requiere una transacción atómica.")
            # No bloquear las tablas de select_related. NO KEY UPDATE es compatible
            # con KEY SHARE y evita ciclos al cambiar relaciones simultáneamente.
            return queryset.select_for_update(of=("self",), no_key=True)
        return queryset

    def filter_queryset(self, queryset):
        if (self.request.method not in SAFE_METHODS
                and self.action in ACCIONES_ESCRITURA_DETALLE):
            return queryset
        return super().filter_queryset(queryset)

    def create(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                return super().create(request, *args, **kwargs)
        except IntegrityError as error:
            convertir_conflicto_integridad(error)

    def update(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                self._bloquear_objeto = True
                return super().update(request, *args, **kwargs)
        except IntegrityError as error:
            convertir_conflicto_integridad(error)
        finally:
            self._bloquear_objeto = False

    def perform_destroy(self, instance):
        try:
            with transaction.atomic():
                # Esperar primero a las escrituras que tienen KEY SHARE. El colector
                # de PROTECT debe ver sus relaciones ya confirmadas, no una foto previa.
                vigente = type(instance).objects.select_for_update().filter(pk=instance.pk).first()
                if vigente is not None:
                    vigente.delete()
        except ProtectedError:
            raise ValidationError({
                "detail": "No se puede eliminar el registro porque tiene registros relacionados."
            }) from None


@documentar_recurso(PropietarioSerializer)
class PropietarioViewSet(RecursoVeterinarioViewSet):
    queryset = Propietario.objects.select_related("creado_por").order_by("id")
    serializer_class = PropietarioSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["nombre", "documento"]


PaginaHistorialSerializer = inline_serializer(
    name="PaginaHistorialCitas",
    fields={
        "count": serializers.IntegerField(),
        "next": serializers.URLField(allow_null=True),
        "previous": serializers.URLField(allow_null=True),
        "results": CitaRespuestaSerializer(many=True),
    },
)


@documentar_recurso(MascotaSerializer)
class MascotaViewSet(RecursoVeterinarioViewSet):
    queryset = Mascota.objects.select_related("propietario", "creado_por").order_by("id")
    serializer_class = MascotaSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["especie"]
    search_fields = ["nombre", "raza"]

    @extend_schema(
        auth=[{"firebaseBearer": []}],
        parameters=[OpenApiParameter("page", int, description="Página de 10 citas.")],
        responses={
            200: PaginaHistorialSerializer,
            401: OpenApiResponse(description="Token Firebase ausente o inválido."),
            404: OpenApiResponse(description="Mascota ajena o inexistente."),
            503: OpenApiResponse(description="Servicio de Firebase no disponible."),
        },
        description="Citas propias de una mascota propia, de todos los estados.",
        examples=[OpenApiExample("Historial", value={
            "count": 1, "next": None, "previous": None, "results": [EJEMPLOS_SALIDA["Cita"]],
        }, response_only=True)],
    )
    @action(detail=True, methods=["get"], filter_backends=[])
    def historial(self, request, pk=None):
        mascota = self.get_object()
        citas = Cita.objects.filter(mascota=mascota, creado_por=request.user).select_related(
            "mascota", "creado_por"
        ).order_by("fecha_hora", "id")
        pagina = self.paginate_queryset(citas)
        if pagina is not None:
            return self.get_paginated_response(CitaSerializer(
                pagina, many=True, context=self.get_serializer_context()).data)
        return Response(CitaSerializer(
            citas, many=True, context=self.get_serializer_context()).data)


@documentar_recurso(CitaSerializer)
class CitaViewSet(RecursoVeterinarioViewSet):
    queryset = Cita.objects.select_related("mascota", "creado_por").order_by("fecha_hora", "id")
    serializer_class = CitaSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, OrdenacionEstableFilter]
    filterset_class = CitaFilter
    search_fields = ["motivo", "mascota_nombre_visible"]
    ordering_fields = ["fecha_hora", "costo"]
    ordering = ["fecha_hora", "id"]

    @extend_schema(
        request=None,
        responses={
            200: CitaRespuestaSerializer,
            400: OpenApiResponse(description="Solo se pueden cancelar citas programadas."),
            401: OpenApiResponse(description="Falta un token válido."),
            403: OpenApiResponse(description="El usuario no es el creador."),
            404: OpenApiResponse(description="Cita inexistente."),
            503: OpenApiResponse(description="Servicio de Firebase no disponible."),
        },
        description="Cancela una cita programada del creador. No requiere cuerpo.",
        examples=[OpenApiExample("Cita cancelada", value={
            **EJEMPLOS_SALIDA["Cita"], "estado": "cancelada",
        }, response_only=True)],
    )
    @action(detail=True, methods=["post"], filter_backends=[])
    def cancelar(self, request, pk=None):
        try:
            with transaction.atomic():
                self._bloquear_objeto = True
                cita = self.get_object()
                if cita.estado != Cita.Estado.PROGRAMADA:
                    raise ValidationError({"estado": ["Solo se pueden cancelar citas programadas."]})
                cita.estado = Cita.Estado.CANCELADA
                cita.save(update_fields=["estado"])
                return Response(self.get_serializer(cita).data)
        finally:
            self._bloquear_objeto = False
