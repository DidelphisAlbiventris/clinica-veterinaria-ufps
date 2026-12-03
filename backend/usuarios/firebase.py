"""Acceso diferido al SDK; ninguna credencial se carga al importar el módulo."""

import json
import os
from threading import Lock

from django.conf import settings
from django.views.decorators.debug import sensitive_variables
from requests.exceptions import RequestException
from rest_framework.exceptions import APIException, AuthenticationFailed


class ServicioFirebaseNoDisponible(APIException):
    status_code = 503
    default_detail = "El servicio de autenticación no está disponible. Inténtalo más tarde."
    default_code = "servicio_autenticacion_no_disponible"


_NOMBRE_APP = "clinica-veterinaria"
_inicializacion = Lock()


def cargar_sdk():
    try:
        import firebase_admin
        from firebase_admin import auth
        from google.auth.exceptions import GoogleAuthError
    except (ImportError, OSError):
        raise ServicioFirebaseNoDisponible() from None
    return firebase_admin, auth, GoogleAuthError


@sensitive_variables()
def obtener_app_firebase():
    # El emulador omite la verificación criptográfica: no se admite en esta API.
    if os.environ.get("FIREBASE_AUTH_EMULATOR_HOST"):
        raise ServicioFirebaseNoDisponible()

    proyecto = settings.FIREBASE_PROJECT_ID
    configuracion = settings.FIREBASE_SERVICE_ACCOUNT_JSON
    if not isinstance(proyecto, str) or not proyecto.strip() or not configuracion:
        raise ServicioFirebaseNoDisponible()
    try:
        # Solo JSON en memoria; no interpretar la configuración como una ruta.
        cuenta = json.loads(configuracion)
        if not isinstance(cuenta, dict) or cuenta.get("project_id") != proyecto:
            raise ServicioFirebaseNoDisponible()
        firebase_admin, _, _ = cargar_sdk()
        with _inicializacion:
            try:
                app = firebase_admin.get_app(_NOMBRE_APP)
            except ValueError:
                certificado = firebase_admin.credentials.Certificate(cuenta)
                app = firebase_admin.initialize_app(
                    certificado,
                    options={"projectId": proyecto, "httpTimeout": 10},
                    name=_NOMBRE_APP,
                )
            if app.project_id != proyecto or app.credential.project_id != proyecto:
                raise ServicioFirebaseNoDisponible()
            return app
    except (ValueError, TypeError, KeyError, OSError):
        # Las excepciones del SDK pueden incluir fragmentos de las credenciales.
        raise ServicioFirebaseNoDisponible() from None


@sensitive_variables()
def verificar_token(token):
    app = obtener_app_firebase()
    firebase_admin, auth, GoogleAuthError = cargar_sdk()
    try:
        datos = auth.verify_id_token(token, app=app, check_revoked=True)
    except auth.CertificateFetchError:
        raise ServicioFirebaseNoDisponible() from None
    except (auth.InvalidIdTokenError, auth.UserDisabledError, auth.UserNotFoundError, ValueError):
        # InvalidIdTokenError incluye expiración y revocación.
        raise AuthenticationFailed("El token no es válido o la cuenta no está disponible.") from None
    except (firebase_admin.exceptions.FirebaseError, GoogleAuthError, RequestException, OSError):
        raise ServicioFirebaseNoDisponible() from None
    return datos, app.project_id
