"""Autenticación Firebase y resolución de identidad local por UID verificado."""

from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.views.decorators.debug import sensitive_variables
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .firebase import ServicioFirebaseNoDisponible, verificar_token
from .models import IdentidadFirebase


@sensitive_variables()
def resolver_usuario(datos):
    uid = datos["uid"]
    Usuario = get_user_model()
    for _ in range(3):
        identidad = IdentidadFirebase.objects.select_related("usuario").filter(
            firebase_uid=uid
        ).first()
        if identidad is not None:
            usuario = identidad.usuario
            break
        try:
            with transaction.atomic():
                nombre = datos.get("name", "")
                correo = datos.get("email", "")
                nombre = nombre.strip() if isinstance(nombre, str) else ""
                correo = correo.strip() if isinstance(correo, str) else ""
                # No convertir un correo demasiado largo en una dirección distinta.
                if len(correo) > Usuario._meta.get_field("email").max_length:
                    correo = ""
                usuario = Usuario(
                    username=uuid4().hex,
                    first_name=nombre[:Usuario._meta.get_field("first_name").max_length],
                    email=correo,
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                )
                usuario.set_unusable_password()
                usuario.save(force_insert=True)
                IdentidadFirebase.objects.create(usuario=usuario, firebase_uid=uid)
            break
        except IntegrityError:
            # El rollback incluye al usuario recién creado. Fuera del bloque atómico
            # se recupera al ganador por UID o se reintenta con otro username.
            continue
    else:
        raise ServicioFirebaseNoDisponible() from None

    if not usuario.is_active:
        raise AuthenticationFailed("La cuenta de usuario está inactiva.")
    return usuario


class FirebaseAuthentication(BaseAuthentication):
    @sensitive_variables()
    def authenticate(self, request):
        if "HTTP_AUTHORIZATION" not in request.META:
            return None
        try:
            encabezado = get_authorization_header(request).split()
            if len(encabezado) != 2 or encabezado[0].lower() != b"bearer":
                raise AuthenticationFailed("El encabezado Authorization debe usar Bearer y un token.")
            token = encabezado[1].decode("ascii")
        except (UnicodeError, AttributeError):
            raise AuthenticationFailed("El encabezado Authorization no es válido.") from None

        datos, proyecto = verificar_token(token)

        if not isinstance(datos, dict):
            raise AuthenticationFailed("La identidad verificada no es válida.")
        uid = datos.get("uid")
        proveedor = datos.get("firebase")
        if (
            datos.get("aud") != proyecto
            or datos.get("iss") != f"https://securetoken.google.com/{proyecto}"
            or not isinstance(uid, str)
            or not 1 <= len(uid) <= 128
            or datos.get("sub") != uid
            or not isinstance(proveedor, dict)
            or proveedor.get("sign_in_provider") != "google.com"
        ):
            raise AuthenticationFailed("El token no corresponde a una identidad Google autorizada.")

        # No conservar el token ni sus datos como request.auth.
        return resolver_usuario(datos), None

    def authenticate_header(self, request):
        return "Bearer"
