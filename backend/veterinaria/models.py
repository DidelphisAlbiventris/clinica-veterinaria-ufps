from datetime import date, datetime
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone


validar_telefono = RegexValidator(
    regex=r"^[+()0-9 .-]*[0-9][+()0-9 .-]*$",
    message="El teléfono debe contener al menos un dígito y no puede incluir letras.",
)


class Propietario(models.Model):
    id = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    documento = models.CharField(max_length=30, unique=True)
    telefono = models.CharField(max_length=20, validators=[validar_telefono])
    correo = models.EmailField(max_length=254, blank=True, default="")
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="propietarios_creados",
    )

    def clean_fields(self, exclude=None):
        for campo in ("nombre", "documento", "telefono", "correo"):
            valor = getattr(self, campo)
            if isinstance(valor, str):
                setattr(self, campo, valor.strip())
        super().clean_fields(exclude=exclude)

    def __str__(self):
        return f"{self.nombre} ({self.documento})"


class Mascota(models.Model):
    class Especie(models.TextChoices):
        PERRO = "perro", "Perro"
        GATO = "gato", "Gato"
        AVE = "ave", "Ave"
        OTRO = "otro", "Otro"

    id = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    especie = models.CharField(max_length=10, choices=Especie.choices)
    raza = models.CharField(max_length=100, blank=True, default="")
    fecha_nacimiento = models.DateField()
    propietario = models.ForeignKey(
        Propietario,
        on_delete=models.PROTECT,
        related_name="mascotas",
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="mascotas_creadas",
    )

    def clean_fields(self, exclude=None):
        for campo in ("nombre", "raza"):
            valor = getattr(self, campo)
            if isinstance(valor, str):
                setattr(self, campo, valor.strip())
        if isinstance(self.fecha_nacimiento, str):
            try:
                self.fecha_nacimiento = self._meta.get_field(
                    "fecha_nacimiento"
                ).to_python(self.fecha_nacimiento)
            except ValidationError:
                pass  # clean_fields asociará el error al campo.
        elif isinstance(self.fecha_nacimiento, datetime):
            self.fecha_nacimiento = self._meta.get_field(
                "fecha_nacimiento"
            ).to_python(self.fecha_nacimiento)
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        if isinstance(self.fecha_nacimiento, date) and self.fecha_nacimiento > timezone.localdate():
            raise ValidationError(
                {"fecha_nacimiento": "La fecha de nacimiento no puede ser futura."}
            )

    def __str__(self):
        return self.nombre


class Cita(models.Model):
    class Estado(models.TextChoices):
        PROGRAMADA = "programada", "Programada"
        ATENDIDA = "atendida", "Atendida"
        CANCELADA = "cancelada", "Cancelada"

    id = models.BigAutoField(primary_key=True)
    mascota = models.ForeignKey(
        Mascota,
        on_delete=models.PROTECT,
        related_name="citas",
    )
    fecha_hora = models.DateTimeField()
    motivo = models.TextField(
        max_length=500,
        validators=[
            MaxLengthValidator(
                500,
                message="El motivo no puede superar los 500 caracteres.",
            )
        ],
    )
    estado = models.CharField(
        max_length=10,
        choices=Estado.choices,
        default=Estado.PROGRAMADA,
    )
    costo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="citas_creadas",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["mascota", "fecha_hora"],
                condition=models.Q(estado="programada"),
                name="unique_cita_programada_mascota_fecha",
            ),
            models.CheckConstraint(
                condition=models.Q(costo__gte=0),
                name="cita_costo_no_negativo",
            ),
        ]

    def clean_fields(self, exclude=None):
        if isinstance(self.motivo, str):
            self.motivo = self.motivo.strip()
        if isinstance(self.fecha_hora, str):
            try:
                self.fecha_hora = self._meta.get_field("fecha_hora").to_python(
                    self.fecha_hora
                )
            except ValidationError:
                pass  # clean_fields asociará el error al campo.
        if isinstance(self.fecha_hora, datetime) and timezone.is_naive(self.fecha_hora):
            self.fecha_hora = timezone.make_aware(
                self.fecha_hora, timezone.get_default_timezone()
            )
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        if (
            self._state.adding
            and isinstance(self.fecha_hora, datetime)
            and self.fecha_hora <= timezone.now()
        ):
            raise ValidationError(
                {"fecha_hora": "La fecha y hora de la cita deben estar en el futuro."}
            )
        if self.estado == self.Estado.PROGRAMADA and self.mascota_id and self.fecha_hora:
            duplicadas = type(self).objects.filter(
                mascota_id=self.mascota_id,
                fecha_hora=self.fecha_hora,
                estado=self.Estado.PROGRAMADA,
            )
            if self.pk:
                duplicadas = duplicadas.exclude(pk=self.pk)
            if duplicadas.exists():
                raise ValidationError(
                    {
                        "fecha_hora": (
                            "La mascota ya tiene una cita programada para esta fecha y hora."
                        )
                    }
                )

    def __str__(self):
        return f"Cita de {self.mascota} el {self.fecha_hora}"
