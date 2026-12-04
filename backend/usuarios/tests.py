import builtins
import json
import os
import traceback
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, close_old_connections, connection, connections, transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.urls import path
from requests.exceptions import ConnectionError as ErrorConexion
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.views import APIView

from .authentication import FirebaseAuthentication, resolver_usuario
from .firebase import ServicioFirebaseNoDisponible, cargar_sdk, obtener_app_firebase
from .models import IdentidadFirebase
from .permissions import IsOwnerOrReadOnly


class IdentidadFirebaseTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(username="usuario_uno")

    def test_asocia_un_usuario_y_conserva_el_uid(self):
        identidad = IdentidadFirebase.objects.create(
            usuario=self.usuario,
            firebase_uid="UID-Mixto-1",
        )

        self.assertEqual(identidad.firebase_uid, "UID-Mixto-1")
        self.assertEqual(self.usuario.identidad_firebase, identidad)

    def test_uid_obligatorio_y_longitud_maxima(self):
        for uid in ("", "x" * 129):
            with self.subTest(uid=uid):
                identidad = IdentidadFirebase(usuario=self.usuario, firebase_uid=uid)
                with self.assertRaises(ValidationError):
                    identidad.full_clean()

    def test_uid_vacio_rechazado_por_la_base_de_datos(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                IdentidadFirebase.objects.create(usuario=self.usuario, firebase_uid="")

    def test_uid_unico(self):
        IdentidadFirebase.objects.create(usuario=self.usuario, firebase_uid="uid-1")
        otro_usuario = get_user_model().objects.create_user(username="usuario_dos")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                IdentidadFirebase.objects.create(usuario=otro_usuario, firebase_uid="uid-1")

    def test_un_usuario_solo_tiene_una_identidad(self):
        IdentidadFirebase.objects.create(usuario=self.usuario, firebase_uid="uid-1")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                IdentidadFirebase.objects.create(usuario=self.usuario, firebase_uid="uid-2")

    def test_admin_es_solo_de_consulta(self):
        administrador = admin.site._registry[IdentidadFirebase]

        self.assertEqual(
            administrador.list_display,
            ("id", "usuario", "firebase_uid"),
        )
        self.assertFalse(administrador.has_add_permission(None))
        self.assertFalse(administrador.has_change_permission(None))
        self.assertFalse(administrador.has_delete_permission(None))


# Valores exclusivamente ficticios. El SDK completo se sustituye para no cargar
# credenciales, bibliotecas criptográficas ni realizar conexiones a Firebase.
PROYECTO_PRUEBA = "clinica-pruebas"
CUENTA_PRUEBA = json.dumps({"type": "service_account", "project_id": PROYECTO_PRUEBA})


def identidad_verificada(uid="uid-prueba", **cambios):
    datos = {
        "uid": uid,
        "sub": uid,
        "aud": PROYECTO_PRUEBA,
        "iss": f"https://securetoken.google.com/{PROYECTO_PRUEBA}",
        "firebase": {"sign_in_provider": "google.com"},
        "name": "Usuario de ejemplo",
        "email": "usuario@example.com",
    }
    datos.update(cambios)
    return datos


class FirebaseSimuladoMixin:
    def setUp(self):
        super().setUp()
        self.enterContext(override_settings(
            FIREBASE_PROJECT_ID=PROYECTO_PRUEBA,
            FIREBASE_SERVICE_ACCOUNT_JSON=CUENTA_PRUEBA,
        ))
        self.enterContext(patch.dict(os.environ, {"FIREBASE_AUTH_EMULATOR_HOST": ""}))
        self.red = self.enterContext(patch(
            "requests.sessions.Session.request",
            side_effect=AssertionError("Las pruebas no permiten conexiones externas."),
        ))
        self.app = SimpleNamespace(
            project_id=PROYECTO_PRUEBA,
            credential=SimpleNamespace(project_id=PROYECTO_PRUEBA),
        )
        self.sdk = Mock()
        self.sdk.get_app.return_value = self.app
        self.sdk.initialize_app.return_value = self.app
        # Reproducir la jerarquía de errores pública del SDK en el doble de prueba.
        error_firebase = type("FirebaseError", (Exception,), {})
        error_token = type("InvalidIdTokenError", (error_firebase,), {})
        self.auth = SimpleNamespace(
            InvalidIdTokenError=error_token,
            ExpiredIdTokenError=type("ExpiredIdTokenError", (error_token,), {}),
            RevokedIdTokenError=type("RevokedIdTokenError", (error_token,), {}),
            UserDisabledError=type("UserDisabledError", (error_firebase,), {}),
            UserNotFoundError=type("UserNotFoundError", (error_firebase,), {}),
            CertificateFetchError=type("CertificateFetchError", (error_firebase,), {}),
            verify_id_token=Mock(return_value=identidad_verificada()),
        )
        self.sdk.exceptions.FirebaseError = error_firebase
        self.error_google = type("GoogleAuthError", (Exception,), {})
        self.cargador = self.enterContext(patch(
            "usuarios.firebase.cargar_sdk",
            return_value=(self.sdk, self.auth, self.error_google),
        ))
        self.fabrica = APIRequestFactory()
        self.cliente = APIClient()

    def tearDown(self):
        self.red.assert_not_called()
        super().tearDown()


class InicializacionFirebaseTests(FirebaseSimuladoMixin, SimpleTestCase):
    def test_configuracion_ausente_no_carga_sdk(self):
        for proyecto, cuenta in (("", CUENTA_PRUEBA), (PROYECTO_PRUEBA, "")):
            with self.subTest(proyecto=proyecto), override_settings(
                FIREBASE_PROJECT_ID=proyecto, FIREBASE_SERVICE_ACCOUNT_JSON=cuenta
            ):
                with self.assertRaises(ServicioFirebaseNoDisponible):
                    obtener_app_firebase()
        self.cargador.assert_not_called()

    def test_json_invalido_o_proyecto_incoherente(self):
        for cuenta in ("json-invalido", "null", "[]", "{}", '{"project_id":"otro"}'):
            with self.subTest(cuenta=cuenta), override_settings(FIREBASE_SERVICE_ACCOUNT_JSON=cuenta):
                with self.assertRaises(ServicioFirebaseNoDisponible):
                    obtener_app_firebase()
        self.cargador.assert_not_called()

    def test_inicializa_una_sola_vez_y_con_timeout(self):
        self.sdk.get_app.side_effect = [ValueError(), self.app]
        self.assertIs(obtener_app_firebase(), self.app)
        self.assertIs(obtener_app_firebase(), self.app)
        self.sdk.credentials.Certificate.assert_called_once_with(json.loads(CUENTA_PRUEBA))
        self.sdk.initialize_app.assert_called_once_with(
            self.sdk.credentials.Certificate.return_value,
            options={"projectId": PROYECTO_PRUEBA, "httpTimeout": 10},
            name="clinica-veterinaria",
        )

    def test_inicializacion_concurrente_no_duplica_app(self):
        estado = {}
        barrera = Barrier(2)

        def buscar(nombre):
            if "app" not in estado:
                raise ValueError()
            return estado["app"]

        def inicializar(*args, **kwargs):
            estado["app"] = self.app
            return self.app

        def obtener():
            barrera.wait(timeout=10)
            return obtener_app_firebase()

        self.sdk.get_app.side_effect = buscar
        self.sdk.initialize_app.side_effect = inicializar
        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            futuros = [ejecutor.submit(obtener) for _ in range(2)]
            self.assertTrue(all(f.result(timeout=15) is self.app for f in futuros))
        self.sdk.initialize_app.assert_called_once()

    def test_rechaza_app_o_credencial_de_otro_proyecto(self):
        for atributo in (self.app, self.app.credential):
            atributo.project_id = "otro"
            with self.assertRaises(ServicioFirebaseNoDisponible):
                obtener_app_firebase()
            atributo.project_id = PROYECTO_PRUEBA

    def test_credenciales_invalidas_no_exponen_el_error_original(self):
        self.sdk.get_app.side_effect = ValueError()
        self.sdk.credentials.Certificate.side_effect = ValueError("secreto-ficticio")
        try:
            obtener_app_firebase()
        except ServicioFirebaseNoDisponible:
            self.assertNotIn("secreto-ficticio", traceback.format_exc())
        else:
            self.fail("Las credenciales inválidas deben rechazarse.")

    def test_emulador_no_puede_omitir_verificacion(self):
        with patch.dict(os.environ, {"FIREBASE_AUTH_EMULATOR_HOST": "localhost:9099"}):
            with self.assertRaises(ServicioFirebaseNoDisponible):
                obtener_app_firebase()
        self.cargador.assert_not_called()

    def test_sdk_no_disponible_produce_error_controlado(self):
        importar = builtins.__import__

        def importar_sin_sdk(nombre, *args, **kwargs):
            if nombre == "firebase_admin":
                raise ImportError("detalle-interno-ficticio")
            return importar(nombre, *args, **kwargs)

        with patch("builtins.__import__", side_effect=importar_sin_sdk):
            with self.assertRaises(ServicioFirebaseNoDisponible) as error:
                cargar_sdk()
        self.assertNotIn("detalle-interno-ficticio", str(error.exception))


class AutenticacionFirebaseTests(FirebaseSimuladoMixin, TestCase):
    def yo(self, encabezado="Bearer token-ficticio"):
        return self.cliente.get("/api/yo/", HTTP_AUTHORIZATION=encabezado)

    def test_sin_encabezado_no_inicializa_firebase(self):
        peticion = self.fabrica.get("/")
        self.assertIsNone(FirebaseAuthentication().authenticate(peticion))
        self.cargador.assert_not_called()

    def test_yo_sin_token_es_401_con_desafio_bearer(self):
        respuesta = self.cliente.get("/api/yo/")
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta["WWW-Authenticate"], "Bearer")
        self.cargador.assert_not_called()

    def test_encabezados_malformados_son_401_sin_verificar(self):
        for encabezado in ("", " ", "Bearer", "Bearer uno dos", "Basic abc", "Token abc", "Bearer á", "Bearer 😀"):
            with self.subTest(encabezado=encabezado):
                respuesta = self.yo(encabezado)
                self.assertEqual(respuesta.status_code, 401)
                self.assertEqual(respuesta["WWW-Authenticate"], "Bearer")
        self.auth.verify_id_token.assert_not_called()

    def test_esquema_bearer_no_distingue_mayusculas(self):
        self.assertEqual(self.yo("bEaReR token-ficticio").status_code, 200)

    def test_token_verificado_con_revocacion_y_contrato_exacto(self):
        respuesta = self.yo()
        usuario = get_user_model().objects.get()
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json(), {
            "id": usuario.pk, "nombre": "Usuario de ejemplo", "correo": "usuario@example.com",
        })
        self.auth.verify_id_token.assert_called_once_with(
            "token-ficticio", app=self.app, check_revoked=True,
        )

    def test_no_conserva_token_en_request_auth(self):
        usuario, autenticacion = FirebaseAuthentication().authenticate(
            self.fabrica.get("/", HTTP_AUTHORIZATION="Bearer token-ficticio")
        )
        self.assertIsNone(autenticacion)
        self.assertEqual(usuario.pk, IdentidadFirebase.objects.get().usuario_id)

    def test_tokens_invalidos_expirados_revocados_y_cuentas_deshabilitadas(self):
        for tipo_error in (
            self.auth.InvalidIdTokenError, self.auth.ExpiredIdTokenError,
            self.auth.RevokedIdTokenError, self.auth.UserDisabledError,
            self.auth.UserNotFoundError, ValueError,
        ):
            with self.subTest(error=tipo_error.__name__):
                self.auth.verify_id_token.side_effect = tipo_error("detalle-secreto-ficticio")
                respuesta = self.yo()
                self.assertEqual(respuesta.status_code, 401)
                self.assertEqual(respuesta["WWW-Authenticate"], "Bearer")
                self.assertNotIn("detalle-secreto-ficticio", respuesta.content.decode())
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(IdentidadFirebase.objects.exists())

    def test_proyecto_emisor_proveedor_y_uid_no_autorizados(self):
        casos = [
            {"aud": "otro"}, {"iss": "https://securetoken.google.com/otro"},
            {"firebase": {"sign_in_provider": "password"}},
            {"firebase": {"sign_in_provider": "custom"}}, {"firebase": None},
            {"firebase": {}}, {"sub": "otro"}, {"uid": ""}, {"uid": None},
            {"uid": "a" * 129, "sub": "a" * 129},
        ]
        for cambios in casos:
            with self.subTest(cambios=cambios):
                self.auth.verify_id_token.return_value = identidad_verificada(**cambios)
                self.assertEqual(self.yo().status_code, 401)
        self.assertFalse(get_user_model().objects.exists())

    def test_datos_verificados_no_son_un_diccionario(self):
        self.auth.verify_id_token.return_value = None
        self.assertEqual(self.yo().status_code, 401)

    def test_errores_de_servicio_son_503_y_no_crean_usuarios(self):
        for tipo_error in (
            self.auth.CertificateFetchError, self.sdk.exceptions.FirebaseError,
            self.error_google, ErrorConexion, OSError,
        ):
            with self.subTest(error=tipo_error.__name__):
                self.auth.verify_id_token.side_effect = tipo_error("detalle-interno-ficticio")
                respuesta = self.yo()
                self.assertEqual(respuesta.status_code, 503)
                self.assertNotIn("WWW-Authenticate", respuesta)
                self.assertNotIn("detalle-interno-ficticio", respuesta.content.decode())
        self.assertFalse(get_user_model().objects.exists())

    @override_settings(FIREBASE_PROJECT_ID="", FIREBASE_SERVICE_ACCOUNT_JSON="")
    def test_firebase_sin_configurar_distingue_401_y_503(self):
        self.assertEqual(self.cliente.get("/api/yo/").status_code, 401)
        self.assertEqual(self.yo("Bearer").status_code, 401)
        self.assertEqual(self.yo().status_code, 503)
        self.auth.verify_id_token.assert_not_called()

    def test_mismo_uid_recupera_usuario_y_no_guarda_token(self):
        primero = self.yo().json()
        segundo = self.yo().json()
        self.assertEqual(primero, segundo)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertEqual(IdentidadFirebase.objects.count(), 1)
        usuario = get_user_model().objects.get()
        self.assertFalse(usuario.has_usable_password())
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.is_superuser)
        self.assertFalse(usuario.user_permissions.exists())
        self.assertFalse(usuario.groups.exists())
        self.assertEqual(len(usuario.username), 32)
        self.assertNotIn("uid-prueba", usuario.username)

    def test_correo_igual_no_vincula_usuarios_ni_administradores(self):
        administrador = get_user_model().objects.create_superuser(
            username="administrador", email="usuario@example.com", password="clave-ficticia",
        )
        ids = []
        for uid in ("uid-uno", "uid-dos"):
            self.auth.verify_id_token.return_value = identidad_verificada(uid=uid)
            ids.append(self.yo().json()["id"])
        self.assertEqual(len(set(ids)), 2)
        self.assertNotIn(administrador.pk, ids)
        self.assertEqual(IdentidadFirebase.objects.count(), 2)
        self.assertEqual(get_user_model().objects.filter(email="usuario@example.com").count(), 3)

    def test_uid_es_sensible_a_mayusculas(self):
        for uid in ("UID", "uid"):
            self.auth.verify_id_token.return_value = identidad_verificada(uid=uid)
            self.assertEqual(self.yo().status_code, 200)
        self.assertEqual(IdentidadFirebase.objects.count(), 2)

    def test_no_reactiva_ni_modifica_usuario_inactivo(self):
        usuario = resolver_usuario(identidad_verificada())
        usuario.is_active = False
        usuario.is_staff = True
        usuario.save()
        self.assertEqual(self.yo().status_code, 401)
        usuario.refresh_from_db()
        self.assertFalse(usuario.is_active)
        self.assertTrue(usuario.is_staff)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_no_modifica_privilegios_contrasena_o_perfil_existente(self):
        usuario = get_user_model().objects.create_superuser(
            username="administrador", password="clave-ficticia", email="local@example.com",
            first_name="Nombre local",
        )
        IdentidadFirebase.objects.create(usuario=usuario, firebase_uid="uid-prueba")
        anterior = (usuario.password, usuario.email, usuario.first_name)
        self.assertEqual(self.yo().status_code, 200)
        usuario.refresh_from_db()
        self.assertTrue(usuario.is_staff)
        self.assertTrue(usuario.is_superuser)
        self.assertEqual((usuario.password, usuario.email, usuario.first_name), anterior)

    def test_nombre_neutro_y_campos_opcionales_ausentes(self):
        self.auth.verify_id_token.return_value = identidad_verificada(name=None, email=None)
        respuesta = self.yo()
        self.assertEqual(respuesta.json()["nombre"], "Usuario")
        self.assertEqual(respuesta.json()["correo"], "")

    def test_longitudes_de_nombre_y_correo(self):
        self.auth.verify_id_token.return_value = identidad_verificada(name="a" * 400, email="b" * 300)
        self.assertEqual(self.yo().status_code, 200)
        usuario = get_user_model().objects.get()
        self.assertEqual(len(usuario.first_name), 150)
        self.assertEqual(usuario.email, "")

    def test_colision_username_reintenta_sin_vincular_ni_dejar_huerfanos(self):
        existente = get_user_model().objects.create_user(username="a" * 32)
        with patch("usuarios.authentication.uuid4", side_effect=[
            SimpleNamespace(hex="a" * 32), SimpleNamespace(hex="b" * 32),
        ]):
            usuario = resolver_usuario(identidad_verificada())
        self.assertNotEqual(usuario.pk, existente.pk)
        self.assertEqual(usuario.username, "b" * 32)
        self.assertEqual(get_user_model().objects.count(), 2)
        self.assertEqual(IdentidadFirebase.objects.count(), 1)

    def test_fallo_persistente_de_identidad_revierte_cada_usuario(self):
        with patch.object(IdentidadFirebase.objects, "create", side_effect=IntegrityError("detalle-ficticio")) as crear:
            respuesta = self.yo()
        self.assertEqual(respuesta.status_code, 503)
        self.assertEqual(crear.call_count, 3)
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(IdentidadFirebase.objects.exists())


class RecursoAisladoView(APIView):
    """Solo para pruebas: no registra rutas en la aplicación real."""

    def get(self, request, propietario_id=None):
        return Response({"publico": True})

    def post(self, request, propietario_id=None):
        if propietario_id is not None:
            self.check_object_permissions(request, SimpleNamespace(creado_por_id=propietario_id))
            return Response({"accion": "permitida"})
        return Response({"creado_por": request.user.pk}, status=201)

    def put(self, request, propietario_id):
        self.check_object_permissions(request, SimpleNamespace(creado_por_id=propietario_id))
        return Response({"creado_por": propietario_id})

    patch = put

    def delete(self, request, propietario_id):
        self.check_object_permissions(request, SimpleNamespace(creado_por_id=propietario_id))
        return Response(status=204)


urlpatterns = [
    path("recurso/", RecursoAisladoView.as_view()),
    path("recurso/<int:propietario_id>/", RecursoAisladoView.as_view()),
]


@override_settings(ROOT_URLCONF="usuarios.tests")
class PermisosFirebaseTests(FirebaseSimuladoMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.usuario = resolver_usuario(identidad_verificada())
        self.otro = get_user_model().objects.create_user(username="otro")

    def test_configuracion_global_solo_firebase_y_permiso_propiedad(self):
        self.assertEqual(api_settings.DEFAULT_AUTHENTICATION_CLASSES, [FirebaseAuthentication])
        self.assertEqual(api_settings.DEFAULT_PERMISSION_CLASSES, [IsOwnerOrReadOnly])
        self.assertEqual(api_settings.PAGE_SIZE, 10)

    @override_settings(FIREBASE_PROJECT_ID="", FIREBASE_SERVICE_ACCOUNT_JSON="")
    def test_lecturas_sin_token_son_401_sin_configurar_firebase(self):
        for metodo in ("get", "head", "options"):
            for ruta in ("/recurso/", f"/recurso/{self.otro.pk}/"):
                with self.subTest(metodo=metodo, ruta=ruta):
                    self.assertEqual(getattr(self.cliente, metodo)(ruta).status_code, 401)
        self.cargador.assert_not_called()

    def test_lectura_con_token_invalido_es_401(self):
        self.auth.verify_id_token.side_effect = self.auth.InvalidIdTokenError("token-alterado")
        for metodo in ("get", "head", "options"):
            respuesta = getattr(self.cliente, metodo)("/recurso/", HTTP_AUTHORIZATION="Bearer falso")
            self.assertEqual(respuesta.status_code, 401)

    def test_lectura_con_token_y_servicio_no_disponible_es_503(self):
        self.auth.verify_id_token.side_effect = self.auth.CertificateFetchError("sin-red")
        self.assertEqual(self.cliente.get("/recurso/", HTTP_AUTHORIZATION="Bearer falso").status_code, 503)

    def test_escrituras_sin_token_son_401(self):
        for metodo in ("post", "put", "patch", "delete"):
            with self.subTest(metodo=metodo):
                respuesta = getattr(self.cliente, metodo)(f"/recurso/{self.usuario.pk}/")
                self.assertEqual(respuesta.status_code, 401)
                self.assertEqual(respuesta["WWW-Authenticate"], "Bearer")
        self.assertEqual(self.cliente.post("/recurso/").status_code, 401)

    def test_creacion_autenticada_no_confia_en_creador_enviado(self):
        respuesta = self.cliente.post(
            "/recurso/", {"creado_por": self.otro.pk, "firebase_uid": "uid-falso"},
            HTTP_AUTHORIZATION="Bearer token-ficticio",
        )
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.json(), {"creado_por": self.usuario.pk})

    def test_edicion_eliminacion_y_acciones_solo_para_creador(self):
        for metodo, exito in (("put", 200), ("patch", 200), ("delete", 204), ("post", 200)):
            for propietario, esperado in ((self.usuario, exito), (self.otro, 403)):
                with self.subTest(metodo=metodo, propio=propietario == self.usuario):
                    respuesta = getattr(self.cliente, metodo)(
                        f"/recurso/{propietario.pk}/",
                        HTTP_AUTHORIZATION="Bearer token-ficticio",
                    )
                    self.assertEqual(respuesta.status_code, esperado)
                    if esperado == 403:
                        self.assertNotIn("WWW-Authenticate", respuesta)

    def test_superusuario_no_tiene_excepcion_de_propiedad(self):
        self.usuario.is_staff = True
        self.usuario.is_superuser = True
        self.usuario.save()
        for metodo in ("put", "patch", "delete", "post"):
            respuesta = getattr(self.cliente, metodo)(
                f"/recurso/{self.otro.pk}/", HTTP_AUTHORIZATION="Bearer token-ficticio",
            )
            self.assertEqual(respuesta.status_code, 403)

    def test_cookie_admin_y_basic_no_autentican_api(self):
        self.cliente.force_login(self.usuario)
        for metodo in ("get", "head", "options", "post"):
            self.assertEqual(getattr(self.cliente, metodo)("/recurso/").status_code, 401)
            self.assertEqual(getattr(self.cliente, metodo)(
                "/recurso/", HTTP_AUTHORIZATION="Basic dTpw").status_code, 401)
        self.auth.verify_id_token.assert_not_called()

    def test_permiso_objeto_para_metodos_seguros_y_anonimos(self):
        from django.contrib.auth.models import AnonymousUser

        permiso = IsOwnerOrReadOnly()
        objeto = SimpleNamespace(creado_por_id=self.usuario.pk)
        for metodo in ("GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"):
            peticion = SimpleNamespace(method=metodo, user=AnonymousUser())
            self.assertEqual(
                permiso.has_object_permission(peticion, None, objeto),
                False,
            )

    def test_permiso_objeto_exige_autoria_en_todos_los_metodos(self):
        permiso = IsOwnerOrReadOnly()
        objeto = SimpleNamespace(creado_por_id=self.usuario.pk)
        for metodo in ("GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"):
            for usuario, permitido in ((self.usuario, True), (self.otro, False)):
                with self.subTest(metodo=metodo, usuario=usuario.pk):
                    peticion = SimpleNamespace(method=metodo, user=usuario)
                    self.assertEqual(permiso.has_object_permission(peticion, None, objeto), permitido)


class DocumentacionYAdminTests(FirebaseSimuladoMixin, TestCase):
    @override_settings(FIREBASE_PROJECT_ID="", FIREBASE_SERVICE_ACCOUNT_JSON="")
    def test_swagger_y_schema_publicos_sin_inicializar_sdk(self):
        for ruta in ("/api/docs/", "/api/schema/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.cliente.get(ruta).status_code, 200)
        self.cargador.assert_not_called()

    def test_documentacion_rechaza_token_invalido(self):
        self.auth.verify_id_token.side_effect = self.auth.InvalidIdTokenError("ficticio")
        for ruta in ("/api/docs/", "/api/schema/"):
            respuesta = self.cliente.get(ruta, HTTP_AUTHORIZATION="Bearer falso")
            self.assertEqual(respuesta.status_code, 401)

    def test_esquema_documenta_bearer_contrato_y_errores(self):
        respuesta = self.cliente.get("/api/schema/", HTTP_ACCEPT="application/vnd.oai.openapi+json")
        self.assertEqual(respuesta.status_code, 200)
        esquema = respuesta.json()
        self.assertEqual(esquema["info"]["title"], "API Clínica Veterinaria")
        self.assertEqual(esquema["info"]["version"], "2.0.0")
        self.assertEqual(esquema["components"]["securitySchemes"], {
            "firebaseBearer": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
        })
        operacion = esquema["paths"]["/api/yo/"]["get"]
        self.assertEqual(operacion["security"], [{"firebaseBearer": []}])
        self.assertEqual(set(operacion["responses"]), {"200", "401", "503"})
        referencia = operacion["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
        campos = esquema["components"]["schemas"][referencia.split("/")[-1]]["properties"]
        self.assertEqual(set(campos), {"id", "nombre", "correo"})

    @override_settings(STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    })
    def test_admin_conserva_login_tradicional_sin_firebase(self):
        administrador = get_user_model().objects.create_superuser(
            username="admin-local", password="clave-ficticia", email="admin@example.com",
        )
        respuesta = self.cliente.post("/admin/login/?next=/admin/", {
            "username": administrador.username, "password": "clave-ficticia", "next": "/admin/",
        })
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(self.cliente.get("/admin/").status_code, 200)
        self.assertEqual(self.cliente.get("/api/yo/").status_code, 401)
        self.assertFalse(IdentidadFirebase.objects.exists())
        self.cargador.assert_not_called()


class ConcurrenciaIdentidadTests(FirebaseSimuladoMixin, TransactionTestCase):
    def test_dos_peticiones_mismo_uid_solo_persisten_un_usuario_y_una_identidad(self):
        self.assertEqual(connection.vendor, "postgresql")
        barrera = Barrier(2)
        crear_identidad = IdentidadFirebase.objects.create

        def crear_simultaneamente(*args, **kwargs):
            # Ambas transacciones ya insertaron su usuario antes de disputar el UID.
            barrera.wait(timeout=15)
            return crear_identidad(*args, **kwargs)

        def autenticar():
            close_old_connections()
            try:
                respuesta = APIClient().get("/api/yo/", HTTP_AUTHORIZATION="Bearer token-ficticio")
                return respuesta.status_code, respuesta.json()
            finally:
                connections.close_all()

        with patch.object(IdentidadFirebase.objects, "create", side_effect=crear_simultaneamente):
            with ThreadPoolExecutor(max_workers=2) as ejecutor:
                futuros = [ejecutor.submit(autenticar) for _ in range(2)]
                resultados = [f.result(timeout=25) for f in futuros]
        self.assertEqual([estado for estado, _ in resultados], [200, 200])
        self.assertEqual(resultados[0][1], resultados[1][1])
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertEqual(IdentidadFirebase.objects.count(), 1)
        self.assertFalse(get_user_model().objects.filter(identidad_firebase__isnull=True).exists())
