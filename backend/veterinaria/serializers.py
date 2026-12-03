from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Cita, Mascota, Propietario


class NombreCreadorField(serializers.CharField):
    def to_representation(self, value):
        return super().to_representation(value).strip() or "Usuario"


@extend_schema_field({
    "type": "string", "format": "decimal", "pattern": r"^\d{1,10}\.\d{2}$",
    "description": "Costo no negativo en COP, entre 0.00 y 9999999999.99.",
})
class CostoCitaField(serializers.DecimalField):
    """Documenta la representación decimal textual sin cambiar el contrato JSON."""


class PropietarioSerializer(serializers.ModelSerializer):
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


class MascotaSerializer(serializers.ModelSerializer):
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


class CitaSerializer(serializers.ModelSerializer):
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
