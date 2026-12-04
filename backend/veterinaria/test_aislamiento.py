"""Contrato privado: Firebase simulado, salvo pruebas indicadas de integridad."""

from datetime import timedelta
from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.db import connection
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIRequestFactory

from .models import Cita, Mascota, Propietario
from .serializers import CitaSerializer, MascotaSerializer
from . import tests as pruebas_base
from .views import CitaViewSet


class DatosAislamientoMixin:
    # Reutilizar fixtures y mock del verificador, no heredar pruebas duplicadas.
    autenticar = pruebas_base.APIClinicaTests.autenticar
    cita = pruebas_base.APIClinicaTests.cita

    def setUp(self):
        pruebas_base.APIClinicaTests.setUp(self)
        self.prop_b = Propietario.objects.create(
            nombre="NombreReservadoB", documento="RESERVADO-B", telefono="123",
            creado_por=self.otro,
        )
        self.pet_b = Mascota.objects.create(
            nombre="MascotaReservadaB", especie="gato", raza="RazaReservadaB",
            propietario=self.prop_b, fecha_nacimiento=timezone.localdate(), creado_por=self.otro,
        )
        self.cita_a = self.cita()
        self.cita_b = self.cita(mascota=self.pet_b, creado_por=self.otro,
                                fecha_hora=self.fecha + timedelta(days=99), motivo="MotivoReservadoB")
        self.recursos = (
            ("propietarios", self.propietario, self.prop_b),
            ("mascotas", self.mascota, self.pet_b),
            ("citas", self.cita_a, self.cita_b),
        )


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class AislamientoClinicaTests(DatosAislamientoMixin, TestCase):
    def test_get_head_options_y_raiz_sin_token_son_401(self):
        rutas = ["/api/", "/api/yo/", f"/api/mascotas/{self.mascota.pk}/historial/"]
        for recurso, propio, ajeno in self.recursos:
            rutas.extend([f"/api/{recurso}/", f"/api/{recurso}/{propio.pk}/",
                          f"/api/{recurso}/{ajeno.pk}/", f"/api/{recurso}/999999/"])
        for ruta in rutas:
            for metodo in ("get", "head", "options"):
                with self.subTest(ruta=ruta, metodo=metodo):
                    r = getattr(self.client, metodo)(ruta)
                    self.assertEqual(r.status_code, 401)
                    self.assertEqual(r["WWW-Authenticate"], "Bearer")

    def test_token_invalido_y_servicio_indisponible_no_se_vuelven_anonimos(self):
        for token, estado in (("invalido", 401), ("sin-servicio", 503)):
            self.autenticar(token)
            for recurso, propio, _ in self.recursos:
                for ruta in (f"/api/{recurso}/", f"/api/{recurso}/{propio.pk}/"):
                    with self.subTest(token=token, ruta=ruta):
                        self.assertEqual(self.client.get(ruta).status_code, estado)

    def test_listas_de_ambas_cuentas_solo_contienen_registros_propios(self):
        for token, usuario in (("autor", self.usuario), ("otro", self.otro)):
            self.autenticar(token)
            for recurso, _, _ in self.recursos:
                with self.subTest(token=token, recurso=recurso):
                    r = self.client.get(f"/api/{recurso}/")
                    self.assertEqual(r.status_code, 200)
                    self.assertEqual(r.data["count"], 1)
                    self.assertEqual({d["creado_por"] for d in r.data["results"]}, {usuario.pk})

    def test_detalles_ajenos_e_inexistentes_son_indistinguibles(self):
        self.autenticar()
        for recurso, propio, ajeno in self.recursos:
            with self.subTest(recurso=recurso):
                self.assertEqual(self.client.get(f"/api/{recurso}/{propio.pk}/").status_code, 200)
                r = self.client.get(f"/api/{recurso}/{ajeno.pk}/")
                inexistente = self.client.get(f"/api/{recurso}/999999/")
                self.assertEqual((r.status_code, inexistente.status_code), (404, 404))
                self.assertEqual(r.data, inexistente.data)

    def test_escrituras_ajenas_preservan_403_aun_con_filtros_y_cuerpo_invalido(self):
        self.autenticar()
        for recurso, _, ajeno in self.recursos:
            antes = type(ajeno).objects.values().get(pk=ajeno.pk)
            for metodo in ("put", "patch", "delete"):
                for query in ("", "?search=sin-coincidencias&especie=otro&mascota=999999&estado=invalido"):
                    with self.subTest(recurso=recurso, metodo=metodo, query=query):
                        r = getattr(self.client, metodo)(f"/api/{recurso}/{ajeno.pk}/{query}", {}, format="json")
                        self.assertEqual(r.status_code, 403)
            self.assertEqual(type(ajeno).objects.values().get(pk=ajeno.pk), antes)

    def test_escrituras_inexistentes_son_404(self):
        self.autenticar()
        for recurso, _, _ in self.recursos:
            for metodo in ("put", "patch", "delete"):
                with self.subTest(recurso=recurso, metodo=metodo):
                    self.assertEqual(getattr(self.client, metodo)(
                        f"/api/{recurso}/999999/?search=nada", {}, format="json").status_code, 404)

    def test_cancelacion_ajena_en_cualquier_estado_es_403(self):
        self.autenticar()
        for estado in Cita.Estado.values:
            self.cita_b.estado = estado
            self.cita_b.save(update_fields=["estado"])
            r = self.client.post(f"/api/citas/{self.cita_b.pk}/cancelar/?search=nada")
            self.assertEqual(r.status_code, 403)
            self.cita_b.refresh_from_db()
            self.assertEqual(self.cita_b.estado, estado)

    def test_relaciones_ajenas_e_inexistentes_en_post_put_patch(self):
        self.autenticar()
        casos = (
            ("mascotas", self.mascota, "propietario", self.prop_b.pk,
             {"nombre": "Nueva", "especie": "ave", "fecha_nacimiento": str(timezone.localdate())}),
            ("citas", self.cita_a, "mascota", self.pet_b.pk,
             {"motivo": "Nueva", "fecha_hora": (self.fecha + timedelta(days=1)).isoformat()}),
        )
        for recurso, objeto, campo, pk_ajeno, datos in casos:
            antes = type(objeto).objects.values().get(pk=objeto.pk)
            cantidad = type(objeto).objects.count()
            for metodo in ("post", "put", "patch"):
                errores = []
                for pk in (pk_ajeno, 999999):
                    ruta = f"/api/{recurso}/" + ("" if metodo == "post" else f"{objeto.pk}/")
                    with self.subTest(recurso=recurso, metodo=metodo, pk=pk):
                        r = getattr(self.client, metodo)(ruta, {**datos, campo: pk}, format="json")
                        self.assertEqual(r.status_code, 400)
                        self.assertEqual(set(r.data), {campo})
                        errores.append(r.data)
                self.assertEqual(errores[0], errores[1])
            self.assertEqual(type(objeto).objects.count(), cantidad)
            self.assertEqual(type(objeto).objects.values().get(pk=objeto.pk), antes)

    def test_historicos_ocultan_ids_nombres_y_no_aparecen_por_busqueda_ajena(self):
        self.autenticar()
        self.mascota.propietario = self.prop_b
        self.mascota.save(update_fields=["propietario"])
        self.cita_a.mascota = self.pet_b
        self.cita_a.save(update_fields=["mascota"])
        for recurso, objeto, campo in (("mascotas", self.mascota, "propietario"),
                                       ("citas", self.cita_a, "mascota")):
            for ruta in (f"/api/{recurso}/{objeto.pk}/", f"/api/{recurso}/"):
                r = self.client.get(ruta)
                datos = r.data["results"][0] if "results" in r.data else r.data
                self.assertIsNone(datos[campo])
                self.assertIsNone(datos[campo + "_nombre"])
        r = self.client.get("/api/citas/?search=MascotaReservadaB")
        self.assertEqual(r.data["count"], 0)
        self.assertEqual(self.client.get("/api/citas/?search=Vacunación").data["count"], 1)
        errores = [self.client.get(f"/api/citas/?mascota={pk}") for pk in (self.pet_b.pk, 999999)]
        self.assertEqual([r.status_code for r in errores], [400, 400])
        self.assertEqual(errores[0].data, errores[1].data)

    def test_patch_historico_exige_reparar_relacion_y_no_cambia_autoria(self):
        self.autenticar()
        self.mascota.propietario = self.prop_b
        self.mascota.save(update_fields=["propietario"])
        self.cita_a.mascota = self.pet_b
        self.cita_a.save(update_fields=["mascota"])
        for recurso, objeto, campo, reparacion, cambio in (
            ("mascotas", self.mascota, "propietario", self.propietario.pk, {"raza": "Nueva"}),
            ("citas", self.cita_a, "mascota", self.mascota.pk, {"motivo": "Nuevo"}),
        ):
            ruta = f"/api/{recurso}/{objeto.pk}/"
            r = self.client.patch(ruta, cambio, format="json")
            self.assertEqual(r.status_code, 400)
            self.assertIn(campo, r.data)
            r = self.client.patch(ruta, {**cambio, campo: reparacion}, format="json")
            self.assertEqual(r.status_code, 200, r.data)
            self.assertEqual(r.data["creado_por"], self.usuario.pk)

    def test_cancelar_y_eliminar_historico_no_requieren_reasignar_autoria(self):
        self.autenticar()
        self.cita_a.mascota = self.pet_b
        self.cita_a.save(update_fields=["mascota"])
        ruta = f"/api/citas/{self.cita_a.pk}/"
        r = self.client.post(ruta + "cancelar/", {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.data["mascota"])
        self.assertIsNone(r.data["mascota_nombre"])
        self.assertEqual(self.client.delete(ruta).status_code, 204)
        self.assertTrue(Mascota.objects.filter(pk=self.pet_b.pk).exists())

    def test_historial_mascota_ajena_404_y_citas_ajenas_excluidas(self):
        self.autenticar()
        self.cita(creado_por=self.otro, fecha_hora=self.fecha + timedelta(hours=1))
        r = self.client.get(f"/api/mascotas/{self.mascota.pk}/historial/")
        self.assertEqual(r.data["count"], 1)
        self.assertEqual(r.data["results"][0]["id"], self.cita_a.pk)
        self.assertEqual(r.data["results"][0]["mascota"], self.mascota.pk)
        self.assertEqual(self.client.get(f"/api/mascotas/{self.pet_b.pk}/historial/").status_code, 404)

    def test_paginacion_intercalada_en_los_tres_recursos(self):
        for i in range(11):
            for usuario, prop, pet in ((self.usuario, self.propietario, self.mascota),
                                       (self.otro, self.prop_b, self.pet_b)):
                Propietario.objects.create(nombre="Pagina", documento=f"P-{usuario.pk}-{i}", telefono="123", creado_por=usuario)
                Mascota.objects.create(nombre="Pagina", especie="ave", propietario=prop,
                                       fecha_nacimiento=timezone.localdate(), creado_por=usuario)
                self.cita(mascota=pet, creado_por=usuario, fecha_hora=self.fecha + timedelta(hours=i + 1))
        self.autenticar()
        for recurso, _, _ in self.recursos:
            primera = self.client.get(f"/api/{recurso}/")
            segunda = self.client.get(f"/api/{recurso}/?page=2")
            self.assertEqual((primera.data["count"], len(primera.data["results"]), len(segunda.data["results"])), (12, 10, 2))
            self.assertIsNone(primera.data["previous"])
            self.assertIsNotNone(primera.data["next"])
            self.assertIsNotNone(segunda.data["previous"])
            self.assertIsNone(segunda.data["next"])
            for fila in primera.data["results"] + segunda.data["results"]:
                self.assertEqual(fila["creado_por"], self.usuario.pk)

    def test_busquedas_y_filtros_no_amplian_conjunto_autorizado(self):
        self.autenticar()
        for ruta in ("propietarios/?search=RESERVADO-B", "mascotas/?search=RazaReservadaB",
                     "mascotas/?especie=gato", "citas/?search=MotivoReservadoB&ordering=-costo"):
            self.assertEqual(self.client.get("/api/" + ruta).data["count"], 0)

    def test_superusuario_no_lee_detalles_ajenos_ni_crea_relaciones_ajenas(self):
        self.autenticar("otro")
        self.assertTrue(self.otro.is_superuser)
        for recurso, propio, _ in self.recursos:
            self.assertEqual(self.client.get(f"/api/{recurso}/{propio.pk}/").status_code, 404)
        r = self.client.post("/api/mascotas/", {
            "nombre": "Nueva", "especie": "ave", "fecha_nacimiento": str(timezone.localdate()),
            "propietario": self.propietario.pk,
        }, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("propietario", r.data)

    def test_usuario_sin_registros_recibe_listas_vacias(self):
        # Aislar el queryset; la verificación Firebase se cubre en los otros casos.
        from django.contrib.auth import get_user_model
        usuario = get_user_model().objects.create_user(username="sin-registros")
        self.client.force_authenticate(usuario)
        for recurso, _, _ in self.recursos:
            r = self.client.get(f"/api/{recurso}/?creado_por={self.usuario.pk}")
            self.assertEqual(r.data, {"count": 0, "next": None, "previous": None, "results": []})

    def test_serializadores_sin_request_o_anonimos_no_ofrecen_relaciones(self):
        for contexto in ({}, {"request": SimpleNamespace(user=AnonymousUser())}):
            for clase, objeto, campo in ((MascotaSerializer, self.mascota, "propietario"),
                                         (CitaSerializer, self.cita_a, "mascota")):
                s = clase(objeto, context=contexto)
                self.assertFalse(s.fields[campo].queryset.exists())
                self.assertIsNone(s.data[campo])

    def test_html_y_options_no_exponen_opciones_ajenas(self):
        self.autenticar()
        for recurso, propio, _ in self.recursos:
            for ruta in (f"/api/{recurso}/", f"/api/{recurso}/{propio.pk}/"):
                for metodo, encabezados in (("get", {"HTTP_ACCEPT": "text/html"}), ("options", {})):
                    r = getattr(self.client, metodo)(ruta, **encabezados)
                    self.assertEqual(r.status_code, 200)
                    self.assertNotIn("NombreReservadoB", r.content.decode())
                    self.assertNotIn("MascotaReservadaB", r.content.decode())

    @override_settings(CORS_ALLOWED_ORIGINS=["https://frontend.example"])
    def test_preflight_no_concede_acceso_a_la_peticion_efectiva(self):
        r = self.client.options("/api/citas/", HTTP_ORIGIN="https://frontend.example",
                                HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
                                HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Access-Control-Allow-Origin"], "https://frontend.example")
        self.assertEqual(self.client.get("/api/citas/", HTTP_ORIGIN="https://frontend.example").status_code, 401)
        denegado = self.client.options("/api/citas/", HTTP_ORIGIN="https://ajeno.example",
                                       HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET")
        self.assertNotIn("Access-Control-Allow-Origin", denegado)

    def test_schema_exige_bearer_y_nulabilidad_solo_en_respuesta(self):
        esquema = self.client.get("/api/schema/?format=json").json()
        for recurso in ("propietarios", "mascotas", "citas"):
            for ruta in (f"/api/{recurso}/", f"/api/{recurso}/{{id}}/"):
                for operacion in esquema["paths"][ruta].values():
                    self.assertEqual(operacion["security"], [{"firebaseBearer": []}])
        self.assertEqual(esquema["paths"]["/api/mascotas/{id}/historial/"]["get"]["security"], [{"firebaseBearer": []}])
        for recurso, campo in (("Mascota", "propietario"), ("Cita", "mascota")):
            entrada = esquema["components"]["schemas"][recurso]["properties"][campo]
            salida = esquema["components"]["schemas"][recurso + "Respuesta"]["properties"]
            self.assertFalse(entrada.get("nullable", False))
            self.assertTrue(salida[campo]["nullable"])
            self.assertTrue(salida[campo + "_nombre"]["nullable"])


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class BloqueosAislamientoTests(DatosAislamientoMixin, TransactionTestCase):
    def test_escrituras_reales_conservan_bloqueo_y_transaccion(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.autenticar()
        for metodo, ruta, cuerpo in (
            ("patch", f"/api/citas/{self.cita_a.pk}/", {"motivo": "Nuevo"}),
            ("put", f"/api/citas/{self.cita_a.pk}/", {"motivo": "Nuevo", "mascota": self.mascota.pk,
                                                       "fecha_hora": self.fecha.isoformat()}),
            ("post", f"/api/citas/{self.cita_a.pk}/cancelar/", {}),
        ):
            self.assertFalse(connection.in_atomic_block)
            with CaptureQueriesContext(connection) as consultas:
                r = getattr(self.client, metodo)(ruta, cuerpo, format="json")
            self.assertEqual(r.status_code, 200, r.data)
            sql = "\n".join(q["sql"] for q in consultas)
            self.assertIn("BEGIN", sql)
            self.assertIn("FOR NO KEY UPDATE", sql)
            self.assertIn("COMMIT", sql)

    def test_formularios_html_y_metadata_no_bloquean_fuera_de_atomic(self):
        self.autenticar()
        for metodo in ("get", "options"):
            with CaptureQueriesContext(connection) as consultas:
                r = getattr(self.client, metodo)(f"/api/citas/{self.cita_a.pk}/", HTTP_ACCEPT="text/html")
            self.assertEqual(r.status_code, 200)
            self.assertFalse(any("FOR NO KEY UPDATE" in q["sql"] for q in consultas))

    def test_indicador_de_bloqueo_fuera_de_atomic_falla_cerrado(self):
        view = CitaViewSet()
        request = APIRequestFactory().patch("/api/citas/1/")
        request.user = self.usuario
        view.request, view.action, view._bloquear_objeto = request, "partial_update", True
        with self.assertRaisesMessage(RuntimeError, "transacción atómica"):
            view.get_queryset()
