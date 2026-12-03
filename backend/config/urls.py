"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

# Registrar la extensión al cargar las rutas, sin inicializar Firebase.
from usuarios.schema import FirebaseAuthenticationExtension  # noqa: F401
from usuarios.views import UsuarioActualView
from veterinaria.views import CitaViewSet, MascotaViewSet, PropietarioViewSet

router = DefaultRouter()
router.register('propietarios', PropietarioViewSet)
router.register('mascotas', MascotaViewSet)
router.register('citas', CitaViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/yo/', UsuarioActualView.as_view(), name='usuario-actual'),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/', include(router.urls)),
]
