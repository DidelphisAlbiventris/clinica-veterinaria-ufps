"""Filtros públicos de citas."""

import django_filters

from .models import Cita


class CitaFilter(django_filters.FilterSet):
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
