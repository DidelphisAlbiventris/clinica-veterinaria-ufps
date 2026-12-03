from django.contrib import admin

from .models import Cita, Mascota, Propietario


@admin.register(Propietario)
class PropietarioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "documento", "telefono", "correo", "creado_por")
    search_fields = ("nombre", "documento", "correo")


@admin.register(Mascota)
class MascotaAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "especie",
        "raza",
        "fecha_nacimiento",
        "propietario",
        "creado_por",
    )
    list_filter = ("especie",)
    search_fields = ("nombre", "raza", "propietario__nombre")


@admin.register(Cita)
class CitaAdmin(admin.ModelAdmin):
    list_display = ("mascota", "fecha_hora", "motivo", "estado", "costo", "creado_por")
    list_filter = ("estado", "fecha_hora")
    search_fields = ("mascota__nombre", "motivo")
