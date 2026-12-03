from django import forms
from django.contrib import admin
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Cita, Mascota, Propietario


class CreadorAdmin(admin.ModelAdmin):
    readonly_fields = ("creado_por",)

    def save_model(self, request, obj, form, change):
        if change:
            obj.creado_por_id = type(obj).objects.values_list(
                "creado_por_id", flat=True
            ).get(pk=obj.pk)
        else:
            obj.creado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(Propietario)
class PropietarioAdmin(CreadorAdmin):
    list_display = ("id", "nombre", "documento", "telefono", "correo", "creado_por")
    search_fields = ("nombre", "documento", "telefono", "correo")


@admin.register(Mascota)
class MascotaAdmin(CreadorAdmin):
    list_display = (
        "id", "nombre", "especie", "raza", "fecha_nacimiento", "propietario", "creado_por"
    )
    search_fields = ("nombre", "raza", "propietario__nombre")
    list_filter = ("especie",)


class FormularioCitaAdmin(forms.ModelForm):
    # El estado observado al abrir el formulario no puede ser falsificado.
    estado_original = forms.CharField(widget=forms.HiddenInput, required=False)

    class Meta:
        model = Cita
        fields = ("mascota", "fecha_hora", "motivo", "estado", "costo")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and not self.is_bound:
            self.initial["estado_original"] = signing.dumps(
                {"id": self.instance.pk, "estado": self.instance.estado},
                salt="veterinaria.cita.admin",
            )

    def clean(self):
        datos = super().clean()
        if not self.instance.pk:
            return datos
        try:
            original = signing.loads(datos.get("estado_original", ""),
                                     salt="veterinaria.cita.admin")
            if original["id"] != self.instance.pk:
                raise signing.BadSignature()
        except (signing.BadSignature, KeyError, TypeError):
            raise ValidationError("Recarga el formulario para confirmar el estado vigente.") from None
        solicitado = datos.get("estado")
        vigente = self.instance.estado
        if solicitado == original["estado"]:
            # Un formulario antiguo conserva la cancelación, aunque envíe programada.
            datos["estado"] = vigente
        elif solicitado is not None and (
            vigente != original["estado"] or vigente != Cita.Estado.PROGRAMADA
        ):
            self.add_error("estado", "El estado cambió o es definitivo. Recarga el formulario.")
        return datos


@admin.register(Cita)
class CitaAdmin(CreadorAdmin):
    form = FormularioCitaAdmin
    list_display = ("id", "mascota", "fecha_hora", "motivo", "estado", "costo", "creado_por")
    search_fields = ("motivo", "mascota__nombre")
    list_filter = ("estado", "fecha_hora")

    def get_object(self, request, object_id, from_field=None):
        # Django Admin envuelve el POST del formulario en una transacción: el
        # bloqueo se mantiene desde la lectura y validación hasta el guardado.
        with transaction.atomic():
            objeto = super().get_object(request, object_id, from_field)
            if objeto is not None and request.method == "POST":
                return Cita.objects.select_for_update(no_key=True).filter(pk=objeto.pk).first()
            return objeto

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            if change:
                vigente = Cita.objects.select_for_update(no_key=True).get(pk=obj.pk)
                obj.creado_por_id = vigente.creado_por_id
                if form is None or "estado" not in form.changed_data:
                    obj.estado = vigente.estado
            super().save_model(request, obj, form, change)
