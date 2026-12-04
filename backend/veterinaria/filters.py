"""Filtros sobre citas autorizadas y opciones relacionales propias."""

import django_filters

from .models import Cita, Mascota


def mascotas_propias(request):
    if request is None or not request.user.is_authenticated:
        return Mascota.objects.none()
    return Mascota.objects.filter(creado_por=request.user).order_by("id")


class CitaFilter(django_filters.FilterSet):
    mascota = django_filters.ModelChoiceFilter(queryset=mascotas_propias)
    # __date convierte DateTimeField a la zona actual (America/Bogota por defecto).
    fecha_hora__date__gte = django_filters.DateFilter(
        field_name="fecha_hora", lookup_expr="date__gte"
    )
    fecha_hora__date__lte = django_filters.DateFilter(
        field_name="fecha_hora", lookup_expr="date__lte"
    )

    class Meta:
        model = Cita
        fields = ["estado", "mascota", "fecha_hora__date__gte", "fecha_hora__date__lte"]
