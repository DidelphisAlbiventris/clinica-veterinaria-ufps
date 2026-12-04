from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Cita, Mascota, Propietario, validar_telefono


class NombreCreadorField(serializers.CharField):
    def to_representation(self, value):
        return super().to_representation(value).strip() or "Usuario"


@extend_schema_field({
    "type": "string", "format": "decimal", "pattern": r"^\d{1,10}\.\d{2}$",
    "description": "Costo no negativo en COP, entre 0.00 y 9999999999.99.",
})
class CostoCitaField(serializers.DecimalField):
    """Documenta la representación decimal textual sin cambiar el contrato JSON."""


@extend_schema_field({
    "type": "string", "pattern": r"^\+?[0-9]+$", "maxLength": 20,
    "description": "Dígitos ASCII, con un único signo + opcional al inicio.",
})
class TelefonoField(serializers.CharField):
    """Conserva espacios de entrada para rechazarlos con el validador del modelo."""


class PropietarioSerializer(serializers.ModelSerializer):
    telefono = TelefonoField(max_length=20, trim_whitespace=False, validators=[validar_telefono])
    creador_nombre = NombreCreadorField(
        source="creado_por.get_full_name", read_only=True
    )

    class Meta:
        model = Propietario
        fields = (
            "id", "nombre", "documento", "telefono", "correo",
            "creado_por", "creador_nombre",
        )
        read_only_fields = ("id", "creado_por", "creador_nombre")
        extra_kwargs = {"documento": {"validators": []}}

    def validate_documento(self, documento):
        duplicados = Propietario.objects.filter(documento=documento)
        if self.instance is not None:
            duplicados = duplicados.exclude(pk=self.instance.pk)
        if duplicados.exists():
            raise serializers.ValidationError(
                "Ya existe un propietario con este documento."
            )
        return documento


class RelacionPropiaMixin:
    """Restringe entradas y opciones; oculta referencias históricas ajenas."""

    campo_relacion = None
    modelo_relacion = None

    def usuario_actual(self):
        return getattr(self.context.get("request"), "user", None)

    def get_fields(self):
        fields = super().get_fields()
        campo = fields[self.campo_relacion]
        if not campo.read_only:
            usuario = self.usuario_actual()
            campo.queryset = self.modelo_relacion.objects.none()
            if usuario is not None and usuario.is_authenticated:
                campo.queryset = self.modelo_relacion.objects.filter(creado_por=usuario)
            campo.error_messages["does_not_exist"] = "Selecciona una relación válida de tu cuenta."
        return fields

    def validate(self, attrs):
        relacionado = attrs.get(
            self.campo_relacion, getattr(self.instance, self.campo_relacion, None)
        )
        usuario = self.usuario_actual()
        if relacionado is not None and (
            usuario is None or not usuario.is_authenticated
            or relacionado.creado_por_id != usuario.pk
        ):
            raise serializers.ValidationError({
                self.campo_relacion: ["Selecciona una relación válida de tu cuenta."]
            })
        return super().validate(attrs)

    def to_representation(self, instance):
        datos = super().to_representation(instance)
        usuario = self.usuario_actual()
        relacionado = getattr(instance, self.campo_relacion)
        if (usuario is None or not usuario.is_authenticated
                or relacionado.creado_por_id != usuario.pk):
            datos[self.campo_relacion] = None
            datos[f"{self.campo_relacion}_nombre"] = None
        return datos


class MascotaSerializer(RelacionPropiaMixin, serializers.ModelSerializer):
    campo_relacion = "propietario"
    modelo_relacion = Propietario
    propietario_nombre = serializers.CharField(source="propietario.nombre", read_only=True)
    creador_nombre = NombreCreadorField(
        source="creado_por.get_full_name", read_only=True
    )

    class Meta:
        model = Mascota
        fields = (
            "id", "nombre", "especie", "raza", "fecha_nacimiento",
            "propietario", "propietario_nombre", "creado_por", "creador_nombre",
        )
        read_only_fields = (
            "id", "propietario_nombre", "creado_por", "creador_nombre",
        )

    def validate_fecha_nacimiento(self, fecha_nacimiento):
        if fecha_nacimiento > timezone.localdate():
            raise serializers.ValidationError(
                "La fecha de nacimiento no puede ser futura."
            )
        return fecha_nacimiento


class CitaSerializer(RelacionPropiaMixin, serializers.ModelSerializer):
    campo_relacion = "mascota"
    modelo_relacion = Mascota
    mascota_nombre = serializers.CharField(source="mascota.nombre", read_only=True)
    costo = CostoCitaField(
        max_digits=12, decimal_places=2, required=False, coerce_to_string=True,
        min_value=0, error_messages={"min_value": "El costo de la cita no puede ser negativo."},
    )
    creador_nombre = NombreCreadorField(
        source="creado_por.get_full_name", read_only=True
    )

    class Meta:
        model = Cita
        fields = (
            "id", "mascota", "mascota_nombre", "fecha_hora", "motivo",
            "estado", "costo", "creado_por", "creador_nombre",
        )
        read_only_fields = (
            "id", "mascota_nombre", "estado", "creado_por", "creador_nombre",
        )
        validators = []

    def validate_fecha_hora(self, fecha_hora):
        if self.instance is None and fecha_hora <= timezone.now():
            raise serializers.ValidationError(
                "La fecha y hora de la cita deben estar en el futuro."
            )
        return fecha_hora

    def validate_costo(self, costo):
        if costo < 0:
            raise serializers.ValidationError(
                "El costo de la cita no puede ser negativo."
            )
        return costo

    def validate(self, attrs):
        attrs = super().validate(attrs)
        mascota = attrs.get("mascota", getattr(self.instance, "mascota", None))
        fecha_hora = attrs.get("fecha_hora", getattr(self.instance, "fecha_hora", None))
        estado = getattr(self.instance, "estado", Cita.Estado.PROGRAMADA)
        if mascota is not None and fecha_hora is not None and estado == Cita.Estado.PROGRAMADA:
            duplicados = Cita.objects.filter(
                mascota=mascota,
                fecha_hora=fecha_hora,
                estado=Cita.Estado.PROGRAMADA,
            )
            if self.instance is not None:
                duplicados = duplicados.exclude(pk=self.instance.pk)
            if duplicados.exists():
                raise serializers.ValidationError({
                    "fecha_hora": (
                        "La mascota ya tiene una cita programada para esta fecha y hora."
                    )
                })
        return attrs

    def update(self, instance, validated_data):
        for campo, valor in validated_data.items():
            setattr(instance, campo, valor)
        if validated_data:
            instance.save(update_fields=validated_data.keys())
        instance.refresh_from_db()
        return instance


class MascotaRespuestaSerializer(MascotaSerializer):
    """Esquema de salida: null solo al ocultar una referencia histórica ajena."""
    propietario = serializers.IntegerField(source="propietario_id", read_only=True, allow_null=True)
    propietario_nombre = serializers.CharField(source="propietario.nombre", read_only=True, allow_null=True)


class CitaRespuestaSerializer(CitaSerializer):
    """La entrada sigue exigiendo una mascota propia, existente y no nula."""
    mascota = serializers.IntegerField(source="mascota_id", read_only=True, allow_null=True)
    mascota_nombre = serializers.CharField(source="mascota.nombre", read_only=True, allow_null=True)
