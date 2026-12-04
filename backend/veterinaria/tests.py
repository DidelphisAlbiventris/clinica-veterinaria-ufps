from datetime import timedelta
from types import SimpleNamespace
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import RequestFactory, SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.test import APIClient

from usuarios.firebase import ServicioFirebaseNoDisponible
from usuarios.models import IdentidadFirebase

from .models import Cita, Mascota, Propietario
from .serializers import CitaSerializer, MascotaSerializer, PropietarioSerializer


class ModelosVeterinariosTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(username="administrador")
        self.propietario = Propietario.objects.create(
            nombre="Carlos Martínez",
            documento="DOC-000001",
            telefono="+573000000001",
            creado_por=self.usuario,
        )
        self.mascota = Mascota.objects.create(
            nombre="Max",
            especie=Mascota.Especie.PERRO,
            fecha_nacimiento=timezone.localdate(),
            propietario=self.propietario,
            creado_por=self.usuario,
        )

    def nueva_cita(self, **campos):
        datos = {
            "mascota": self.mascota,
            "fecha_hora": timezone.now() + timedelta(days=1),
            "motivo": "Vacunación anual",
            "creado_por": self.usuario,
        }
        datos.update(campos)
        return Cita(**datos)

    def test_campos_predeterminados_y_relaciones_inversas(self):
        cita = self.nueva_cita()
        cita.full_clean()
        cita.save()

        self.assertEqual(self.propietario.correo, "")
        self.assertEqual(self.mascota.raza, "")
        self.assertEqual(cita.estado, Cita.Estado.PROGRAMADA)
        self.assertEqual(cita.costo, Decimal("0.00"))
        self.assertEqual(list(self.usuario.propietarios_creados.all()), [self.propietario])
        self.assertEqual(list(self.usuario.mascotas_creadas.all()), [self.mascota])
        self.assertEqual(list(self.usuario.citas_creadas.all()), [cita])
        self.assertEqual(list(self.propietario.mascotas.all()), [self.mascota])
        self.assertEqual(list(self.mascota.citas.all()), [cita])
        self.assertIn("Carlos Martínez", str(self.propietario))
        self.assertEqual(str(self.mascota), "Max")
        self.assertIn("Max", str(cita))

    def test_propietario_normaliza_texto_y_valida_telefono_y_documento(self):
        propietario = Propietario(
            nombre="  Ana  ", documento="  DOC-2  ", telefono="+573001234567",
            creado_por=self.usuario,
        )
        propietario.full_clean()
        self.assertEqual((propietario.nombre, propietario.documento), ("Ana", "DOC-2"))
        self.assertEqual(propietario.telefono, "+573001234567")

        for telefono in ("solo letras", "   ", " 123", "123 ", "-123", "12-3", "12.3", "+1+23", "(123)", "1\n", "１２３"):
            with self.subTest(telefono=telefono):
                propietario.telefono = telefono
                with self.assertRaises(ValidationError):
                    propietario.full_clean()

        propietario.telefono = "3001234567"
        propietario.documento = self.propietario.documento
        with self.assertRaises(ValidationError):
            propietario.full_clean()

    def test_propietario_acepta_telefono_ascii_con_prefijo_opcional(self):
        for telefono in ("0", "3001234567", "+573001234567", "+" + "1" * 19):
            with self.subTest(telefono=telefono):
                self.propietario.telefono = telefono
                self.propietario.full_clean()
                self.assertEqual(self.propietario.telefono, telefono)

    def test_mascota_valida_especie_y_fecha_de_nacimiento(self):
        self.mascota.especie = "reptil"
        with self.assertRaises(ValidationError):
            self.mascota.full_clean()

        self.mascota.especie = Mascota.Especie.PERRO
        self.mascota.fecha_nacimiento = timezone.localdate() + timedelta(days=1)
        with self.assertRaisesMessage(ValidationError, "no puede ser futura"):
            self.mascota.full_clean()

    def test_cita_valida_fecha_solo_al_crear_y_motivo_obligatorio(self):
        cita = self.nueva_cita(fecha_hora=timezone.now() - timedelta(days=1))
        with self.assertRaisesMessage(ValidationError, "deben estar en el futuro"):
            cita.full_clean()

        cita.fecha_hora = timezone.now() + timedelta(days=1)
        cita.motivo = "   "
        with self.assertRaises(ValidationError):
            cita.full_clean()

        cita.motivo = "Consulta"
        cita.full_clean()
        cita.save()
        cita.fecha_hora = timezone.now() - timedelta(days=1)
        cita.motivo = "Consulta de seguimiento"
        cita.full_clean()

    def test_cita_valida_costo_y_longitud_del_motivo(self):
        cita = self.nueva_cita(costo=Decimal("-0.01"))
        with self.assertRaises(ValidationError):
            cita.full_clean()

        cita.costo = Decimal("0.00")
        cita.motivo = "x" * 500
        cita.full_clean()

        cita.motivo = "x" * 501
        with self.assertRaises(ValidationError) as error:
            cita.full_clean()
        self.assertIn("motivo", error.exception.message_dict)
        self.assertIn(
            "El motivo no puede superar los 500 caracteres.",
            error.exception.message_dict["motivo"],
        )

    def test_documento_unico_en_base_de_datos(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Propietario.objects.create(
                    nombre="Otro", documento=self.propietario.documento,
                    telefono="3001234567", creado_por=self.usuario,
                )

    def test_cita_programada_duplicada_en_modelo_y_base_de_datos(self):
        original = self.nueva_cita()
        original.save()
        duplicada = self.nueva_cita(fecha_hora=original.fecha_hora)

        with self.assertRaisesMessage(ValidationError, "ya tiene una cita programada"):
            duplicada.full_clean()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                duplicada.save()

        original.estado = Cita.Estado.CANCELADA
        original.save()
        duplicada.full_clean()
        duplicada.save()

    def test_costo_negativo_rechazado_por_base_de_datos(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.nueva_cita(costo=Decimal("-1.00")).save()

    def test_relaciones_protect_impiden_eliminaciones_indirectas(self):
        self.nueva_cita().save()
        for objeto in (self.usuario, self.propietario, self.mascota):
            with self.subTest(modelo=type(objeto).__name__):
                with self.assertRaises(ProtectedError):
                    objeto.delete()

    def test_admin_asigna_y_conserva_creador(self):
        otro_usuario = get_user_model().objects.create_user(username="otro_admin")
        request = RequestFactory().post("/admin/veterinaria/propietario/add/")
        request.user = self.usuario

        for modelo, campos in (
            (Propietario, {"nombre": "Ana", "documento": "DOC-2", "telefono": "3001234567"}),
            (Mascota, {"nombre": "Luna", "especie": Mascota.Especie.GATO,
                       "fecha_nacimiento": timezone.localdate(), "propietario": self.propietario}),
            (Cita, {"mascota": self.mascota,
                    "fecha_hora": timezone.now() + timedelta(days=2), "motivo": "Control"}),
        ):
            with self.subTest(modelo=modelo.__name__):
                administrador = admin.site._registry[modelo]
                self.assertIn("creado_por", administrador.get_readonly_fields(request))
                objeto = modelo(**campos)
                administrador.save_model(request, objeto, None, change=False)
                self.assertEqual(objeto.creado_por, self.usuario)

                objeto.creado_por = otro_usuario
                administrador.save_model(request, objeto, None, change=True)
                objeto.refresh_from_db()
                self.assertEqual(objeto.creado_por, self.usuario)


class SerializadoresVeterinariosTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="usuario_interno", first_name="Ana", last_name="López",
            email="privado@example.com",
        )
        self.otro_usuario = get_user_model().objects.create_user(username="otro")
        self.propietario = Propietario.objects.create(
            nombre="Carlos Martínez", documento="DOC-1", telefono="3001234567",
            creado_por=self.usuario,
        )
        self.mascota = Mascota.objects.create(
            nombre="Max", especie=Mascota.Especie.PERRO,
            fecha_nacimiento=timezone.localdate(), propietario=self.propietario,
            creado_por=self.usuario,
        )
        self.fecha_futura = timezone.now() + timedelta(days=3)

    def serializar(self, clase, *args, **kwargs):
        return clase(*args, context={"request": SimpleNamespace(user=self.usuario)}, **kwargs)

    def datos_propietario(self, **cambios):
        datos = {"nombre": "Lucía Pérez", "documento": "DOC-2", "telefono": "+573001234567"}
        datos.update(cambios)
        return datos

    def datos_mascota(self, **cambios):
        datos = {
            "nombre": "Luna", "especie": "gato",
            "fecha_nacimiento": timezone.localdate().isoformat(),
            "propietario": self.propietario.pk,
        }
        datos.update(cambios)
        return datos

    def datos_cita(self, **cambios):
        datos = {
            "mascota": self.mascota.pk,
            "fecha_hora": self.fecha_futura.isoformat(),
            "motivo": "Vacunación anual",
        }
        datos.update(cambios)
        return datos

    def test_serializacion_respeta_campos_tipos_y_derivados(self):
        cita = Cita.objects.create(
            mascota=self.mascota, fecha_hora=self.fecha_futura,
            motivo="Vacunación anual", costo=Decimal("45000.00"),
            creado_por=self.usuario,
        )
        propietario = self.serializar(PropietarioSerializer, self.propietario).data
        mascota = self.serializar(MascotaSerializer, self.mascota).data
        cita_datos = self.serializar(CitaSerializer, cita).data

        self.assertEqual(propietario, {
            "id": self.propietario.pk, "nombre": "Carlos Martínez",
            "documento": "DOC-1", "telefono": "3001234567", "correo": "",
            "creado_por": self.usuario.pk, "creador_nombre": "Ana López",
        })
        self.assertEqual(mascota, {
            "id": self.mascota.pk, "nombre": "Max", "especie": "perro",
            "raza": "", "fecha_nacimiento": timezone.localdate().isoformat(),
            "propietario": self.propietario.pk,
            "propietario_nombre": "Carlos Martínez",
            "creado_por": self.usuario.pk, "creador_nombre": "Ana López",
        })
        self.assertEqual(set(cita_datos), {
            "id", "mascota", "mascota_nombre", "fecha_hora", "motivo",
            "estado", "costo", "creado_por", "creador_nombre",
        })
        self.assertEqual(cita_datos["mascota"], self.mascota.pk)
        self.assertEqual(cita_datos["mascota_nombre"], "Max")
        self.assertEqual(cita_datos["estado"], "programada")
        self.assertEqual(cita_datos["costo"], "45000.00")
        self.assertEqual(cita_datos["creado_por"], self.usuario.pk)
        self.assertEqual(cita_datos["creador_nombre"], "Ana López")
        self.assertEqual(
            self.serializar(CitaSerializer).fields["fecha_hora"].to_internal_value(cita_datos["fecha_hora"]),
            self.fecha_futura,
        )
        for datos in (propietario, mascota, cita_datos):
            self.assertNotIn("usuario_interno", str(datos))
            self.assertNotIn("privado@example.com", str(datos))
            self.assertNotIn("firebase_uid", datos)

    def test_creacion_valida_y_valores_predeterminados(self):
        propietario = self.serializar(PropietarioSerializer, data=self.datos_propietario(documento="  DOC-2  "))
        self.assertTrue(propietario.is_valid(), propietario.errors)
        propietario = propietario.save(creado_por=self.usuario)
        self.assertEqual(propietario.documento, "DOC-2")
        self.assertEqual(propietario.correo, "")

        mascota = self.serializar(MascotaSerializer, data=self.datos_mascota())
        self.assertTrue(mascota.is_valid(), mascota.errors)
        mascota = mascota.save(creado_por=self.usuario)
        self.assertEqual(mascota.raza, "")

        cita = self.serializar(CitaSerializer, data=self.datos_cita(mascota=mascota.pk))
        self.assertTrue(cita.is_valid(), cita.errors)
        cita = cita.save(creado_por=self.usuario)
        self.assertEqual(cita.estado, Cita.Estado.PROGRAMADA)
        self.assertEqual(cita.costo, Decimal("0.00"))
        self.assertEqual(self.serializar(CitaSerializer, cita).data["costo"], "0.00")

    def test_campos_obligatorios_y_formatos_invalidos(self):
        casos = (
            (PropietarioSerializer, {}, ("nombre", "documento", "telefono")),
            (MascotaSerializer, {}, ("nombre", "especie", "fecha_nacimiento", "propietario")),
            (CitaSerializer, {}, ("mascota", "fecha_hora", "motivo")),
            (PropietarioSerializer, self.datos_propietario(nombre="   "), ("nombre",)),
            (PropietarioSerializer, self.datos_propietario(telefono="abc"), ("telefono",)),
            (PropietarioSerializer, self.datos_propietario(correo="sin-arroba"), ("correo",)),
            (MascotaSerializer, self.datos_mascota(especie="reptil"), ("especie",)),
            (MascotaSerializer, self.datos_mascota(fecha_nacimiento="ayer"), ("fecha_nacimiento",)),
            (MascotaSerializer, self.datos_mascota(propietario=999999), ("propietario",)),
            (MascotaSerializer, self.datos_mascota(propietario={"id": self.propietario.pk}), ("propietario",)),
            (CitaSerializer, self.datos_cita(mascota=999999), ("mascota",)),
            (CitaSerializer, self.datos_cita(fecha_hora="ayer"), ("fecha_hora",)),
            (CitaSerializer, self.datos_cita(motivo="   "), ("motivo",)),
            (CitaSerializer, self.datos_cita(costo="abc"), ("costo",)),
            (CitaSerializer, self.datos_cita(costo="1.001"), ("costo",)),
            (CitaSerializer, self.datos_cita(costo="10000000000.00"), ("costo",)),
        )
        for clase, datos, campos in casos:
            with self.subTest(clase=clase.__name__, datos=datos):
                serializer = self.serializar(clase, data=datos)
                self.assertFalse(serializer.is_valid())
                self.assertTrue(set(campos).issubset(serializer.errors))

    def test_limites_de_longitud(self):
        casos = (
            (PropietarioSerializer, self.datos_propietario, "nombre", 150),
            (PropietarioSerializer, self.datos_propietario, "documento", 30),
            (PropietarioSerializer, self.datos_propietario, "telefono", 20),
            (PropietarioSerializer, self.datos_propietario, "correo", 254),
            (MascotaSerializer, self.datos_mascota, "nombre", 100),
            (MascotaSerializer, self.datos_mascota, "raza", 100),
            (CitaSerializer, self.datos_cita, "motivo", 500),
        )
        for clase, fabrica, campo, limite in casos:
            with self.subTest(clase=clase.__name__, campo=campo):
                valor = "a" * limite
                if campo == "telefono":
                    valor = "1" * limite
                if campo == "correo":
                    valor = "a" * (limite - len("@ejemplo.com")) + "@ejemplo.com"
                serializer = self.serializar(clase, data=fabrica(**{campo: valor}))
                self.assertTrue(serializer.is_valid(), serializer.errors)
                valor_largo = valor + ("a" if campo != "correo" else "b")
                serializer = self.serializar(clase, data=fabrica(**{campo: valor_largo}))
                self.assertFalse(serializer.is_valid())
                self.assertIn(campo, serializer.errors)

    def test_documento_duplicado_y_actualizacion_de_la_misma_instancia(self):
        serializer = self.serializar(PropietarioSerializer, data=self.datos_propietario(documento=" DOC-1 "))
        self.assertFalse(serializer.is_valid())
        self.assertIn("Ya existe un propietario", str(serializer.errors["documento"]))

        serializer = self.serializar(PropietarioSerializer,
            self.propietario, data={"documento": " DOC-1 ", "telefono": "3111234567"},
            partial=True,
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.propietario.refresh_from_db()
        self.assertEqual(self.propietario.documento, "DOC-1")
        self.assertEqual(self.propietario.telefono, "3111234567")

    def test_fechas_de_negocio_y_costo_negativo(self):
        casos = (
            (MascotaSerializer, self.datos_mascota(
                fecha_nacimiento=(timezone.localdate() + timedelta(days=1)).isoformat()
            ), "fecha_nacimiento", "no puede ser futura"),
            (CitaSerializer, self.datos_cita(
                fecha_hora=(timezone.now() - timedelta(days=1)).isoformat()
            ), "fecha_hora", "deben estar en el futuro"),
            (CitaSerializer, self.datos_cita(costo="-0.01"), "costo", "no puede ser negativo"),
        )
        for clase, datos, campo, mensaje in casos:
            with self.subTest(campo=campo, datos=datos):
                serializer = self.serializar(clase, data=datos)
                self.assertFalse(serializer.is_valid())
                self.assertIn(mensaje, str(serializer.errors[campo]))

    def test_citas_programadas_duplicadas_y_exclusion_de_instancia(self):
        original = Cita.objects.create(
            mascota=self.mascota, fecha_hora=self.fecha_futura,
            motivo="Control", creado_por=self.usuario,
        )
        duplicada = self.serializar(CitaSerializer, data=self.datos_cita())
        self.assertFalse(duplicada.is_valid())
        self.assertIn("ya tiene una cita programada", str(duplicada.errors["fecha_hora"]))

        misma = self.serializar(CitaSerializer, original, data={"motivo": "Seguimiento"}, partial=True)
        self.assertTrue(misma.is_valid(), misma.errors)
        misma.save()

        otra_mascota = Mascota.objects.create(
            nombre="Sol", especie="gato", fecha_nacimiento=timezone.localdate(),
            propietario=self.propietario, creado_por=self.usuario,
        )
        otra = self.serializar(CitaSerializer, data=self.datos_cita(mascota=otra_mascota.pk))
        self.assertTrue(otra.is_valid(), otra.errors)
        otra.save(creado_por=self.usuario)

    def test_patch_comprueba_duplicados_con_valores_omitidos_y_estado_efectivo(self):
        otra_fecha = self.fecha_futura + timedelta(days=1)
        cita = Cita.objects.create(
            mascota=self.mascota, fecha_hora=otra_fecha,
            motivo="Control", creado_por=self.usuario,
        )
        otra_mascota = Mascota.objects.create(
            nombre="Sol", especie="gato", fecha_nacimiento=timezone.localdate(),
            propietario=self.propietario, creado_por=self.usuario,
        )
        existente = Cita.objects.create(
            mascota=otra_mascota, fecha_hora=otra_fecha,
            motivo="Control", creado_por=self.usuario,
        )
        for cambio in (
            {"mascota": otra_mascota.pk},
            {"fecha_hora": otra_fecha.isoformat()},
        ):
            instancia = cita if "mascota" in cambio else Cita.objects.create(
                mascota=otra_mascota, fecha_hora=otra_fecha + timedelta(days=1),
                motivo="Control", creado_por=self.usuario,
            )
            with self.subTest(cambio=cambio):
                serializer = self.serializar(CitaSerializer, instancia, data=cambio, partial=True)
                self.assertFalse(serializer.is_valid())
                self.assertIn("fecha_hora", serializer.errors)

        existente.estado = Cita.Estado.ATENDIDA
        existente.save(update_fields=["estado"])
        serializer = self.serializar(CitaSerializer, cita, data={"mascota": otra_mascota.pk}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()

        cita.estado = Cita.Estado.CANCELADA
        cita.save(update_fields=["estado"])
        Cita.objects.create(
            mascota=self.mascota, fecha_hora=otra_fecha,
            motivo="Nueva", creado_por=self.usuario,
        )
        serializer = self.serializar(CitaSerializer, cita, data={"mascota": self.mascota.pk}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_patch_conserva_campos_omitidos_y_permite_cita_antigua(self):
        cita = Cita.objects.create(
            mascota=self.mascota, fecha_hora=timezone.now() - timedelta(days=1),
            motivo="Control", costo=Decimal("25.50"), creado_por=self.usuario,
        )
        serializer = self.serializar(CitaSerializer, cita, data={"motivo": "Seguimiento"}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        cita.refresh_from_db()
        self.assertEqual(cita.motivo, "Seguimiento")
        self.assertEqual(cita.costo, Decimal("25.50"))
        self.assertLess(cita.fecha_hora, timezone.now())
        self.assertEqual(cita.estado, Cita.Estado.PROGRAMADA)

    def test_campos_protegidos_no_se_aplican_en_creacion_ni_actualizacion(self):
        for clase, datos, protegidos in (
            (PropietarioSerializer, self.datos_propietario(documento="DOC-3"),
             {"id": 999, "creado_por": self.otro_usuario.pk, "creador_nombre": "Falso"}),
            (MascotaSerializer, self.datos_mascota(),
             {"id": 999, "creado_por": self.otro_usuario.pk,
              "creador_nombre": "Falso", "propietario_nombre": "Falso"}),
            (CitaSerializer, self.datos_cita(),
             {"id": 999, "creado_por": self.otro_usuario.pk,
              "creador_nombre": "Falso", "mascota_nombre": "Falso", "estado": "atendida"}),
        ):
            with self.subTest(clase=clase.__name__):
                serializer = self.serializar(clase, data={**datos, **protegidos})
                self.assertTrue(serializer.is_valid(), serializer.errors)
                self.assertTrue(set(protegidos).isdisjoint(serializer.validated_data))
                instancia = serializer.save(creado_por=self.usuario)
                self.assertNotEqual(instancia.pk, 999)
                self.assertEqual(instancia.creado_por, self.usuario)
                if isinstance(instancia, Cita):
                    self.assertEqual(instancia.estado, Cita.Estado.PROGRAMADA)

                serializer = self.serializar(clase, instancia, data=protegidos, partial=True)
                self.assertTrue(serializer.is_valid(), serializer.errors)
                serializer.save()
                instancia.refresh_from_db()
                self.assertEqual(instancia.creado_por, self.usuario)
                self.assertNotEqual(instancia.pk, 999)
                if isinstance(instancia, Cita):
                    self.assertEqual(instancia.estado, Cita.Estado.PROGRAMADA)

    def test_actualizacion_de_cita_no_restaurara_estado_cambiado_en_base_de_datos(self):
        cita = Cita.objects.create(
            mascota=self.mascota, fecha_hora=self.fecha_futura,
            motivo="Control", creado_por=self.usuario,
        )
        serializer = self.serializar(CitaSerializer, cita, data={"motivo": "Seguimiento"}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        Cita.objects.filter(pk=cita.pk).update(estado=Cita.Estado.CANCELADA)
        serializer.save()
        cita.refresh_from_db()
        self.assertEqual(cita.estado, Cita.Estado.CANCELADA)
        self.assertEqual(cita.motivo, "Seguimiento")


class APIClinicaTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.usuario = get_user_model().objects.create_user(username="autor", first_name="Ana")
        self.otro = get_user_model().objects.create_user(username="otro", is_superuser=True)
        IdentidadFirebase.objects.create(usuario=self.usuario, firebase_uid="uid-autor")
        IdentidadFirebase.objects.create(usuario=self.otro, firebase_uid="uid-otro")

        def verificar(token):
            if token == "invalido":
                raise AuthenticationFailed("Token inválido.")
            if token == "sin-servicio":
                raise ServicioFirebaseNoDisponible()
            uid = {"autor": "uid-autor", "otro": "uid-otro"}[token]
            return {
                "uid": uid, "sub": uid, "aud": "proyecto-prueba",
                "iss": "https://securetoken.google.com/proyecto-prueba",
                "firebase": {"sign_in_provider": "google.com"},
            }, "proyecto-prueba"

        parche = patch("usuarios.authentication.verificar_token", side_effect=verificar)
        parche.start()
        self.addCleanup(parche.stop)
        self.propietario = Propietario.objects.create(
            nombre="Carlos Martínez", documento="DOC-1", telefono="3001234567",
            creado_por=self.usuario,
        )
        self.mascota = Mascota.objects.create(
            nombre="Max", especie="perro", raza="Labrador",
            fecha_nacimiento=timezone.localdate(), propietario=self.propietario,
            creado_por=self.usuario,
        )
        self.fecha = timezone.now() + timedelta(days=7)

    def autenticar(self, token="autor"):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def cita(self, **cambios):
        datos = {
            "mascota": self.mascota, "fecha_hora": self.fecha,
            "motivo": "Vacunación anual", "creado_por": self.usuario,
        }
        datos.update(cambios)
        return Cita.objects.create(**datos)

    def test_lecturas_autenticadas_y_rutas_conservadas(self):
        cita = self.cita()
        for ruta in (
            "/api/", "/api/propietarios/", f"/api/propietarios/{self.propietario.pk}/",
            "/api/mascotas/", f"/api/mascotas/{self.mascota.pk}/",
            "/api/citas/", f"/api/citas/{cita.pk}/",
            f"/api/mascotas/{self.mascota.pk}/historial/", "/api/docs/", "/api/schema/",
        ):
            with self.subTest(ruta=ruta):
                esperado = 200 if ruta in ("/api/docs/", "/api/schema/") else 401
                self.assertEqual(self.client.get(ruta).status_code, esperado)
        self.assertEqual(self.client.get("/api/yo/").status_code, 401)
        self.autenticar()
        self.assertEqual(self.client.get("/api/mascotas/999999/").status_code, 404)

    def test_escrituras_exigen_token_y_firebase_no_disponible(self):
        for ruta in ("/api/propietarios/", "/api/mascotas/", "/api/citas/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.post(ruta, {}, format="json").status_code, 401)
        self.assertEqual(self.client.patch(f"/api/mascotas/{self.mascota.pk}/", {}, format="json").status_code, 401)
        self.autenticar("invalido")
        self.assertEqual(self.client.get("/api/citas/").status_code, 401)
        self.autenticar("sin-servicio")
        self.assertEqual(self.client.get("/api/citas/").status_code, 503)

    def test_crud_propietario_y_creador_inmutable(self):
        self.autenticar()
        respuesta = self.client.post("/api/propietarios/", {
            "nombre": "Lucía", "documento": "DOC-2", "telefono": "3111234567",
            "creado_por": self.otro.pk,
        }, format="json")
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        pk = respuesta.data["id"]
        self.assertEqual(respuesta.data["creado_por"], self.usuario.pk)
        respuesta = self.client.put(f"/api/propietarios/{pk}/", {
            "nombre": "Lucía Pérez", "documento": "DOC-2", "telefono": "3111234567",
            "creado_por": self.otro.pk,
        }, format="json")
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data["creado_por"], self.usuario.pk)
        self.assertEqual(self.client.delete(f"/api/propietarios/{pk}/").status_code, 204)

    def test_telefono_valido_e_invalido_en_post_put_y_patch(self):
        self.autenticar()
        ruta = "/api/propietarios/"
        datos = {"nombre": "Lucía", "documento": "DOC-TELEFONO", "telefono": "+573001234567"}
        respuesta = self.client.post(ruta, datos, format="json")
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        propietario_id = respuesta.data["id"]
        detalle = f"{ruta}{propietario_id}/"
        for metodo, valido in (("put", "3001234567"), ("patch", "+123")):
            with self.subTest(metodo=metodo, telefono=valido):
                cuerpo = {**datos, "telefono": valido} if metodo == "put" else {"telefono": valido}
                respuesta = getattr(self.client, metodo)(detalle, cuerpo, format="json")
                self.assertEqual(respuesta.status_code, 200, respuesta.data)
                self.assertEqual(respuesta.data["telefono"], valido)
        for telefono in ("-123", "abc", "12 3", " 123", "123 ", "1+23", "++123", "12-3", "12.3", "(123)", "1\n", "１２３", "+"):
            for metodo in ("post", "put", "patch"):
                with self.subTest(metodo=metodo, telefono=telefono):
                    cuerpo = {**datos, "documento": "DOC-OTRO", "telefono": telefono} if metodo == "post" else (
                        {**datos, "telefono": telefono} if metodo == "put" else {"telefono": telefono}
                    )
                    respuesta = getattr(self.client, metodo)(ruta if metodo == "post" else detalle, cuerpo, format="json")
                    self.assertEqual(respuesta.status_code, 400, respuesta.data)
                    self.assertIn("telefono", respuesta.data)
                    self.assertEqual(Propietario.objects.get(pk=propietario_id).telefono, "+123")

    def test_crud_mascota_y_cita_con_campos_protegidos(self):
        self.autenticar()
        mascota = self.client.post("/api/mascotas/", {
            "nombre": "Luna", "especie": "gato", "fecha_nacimiento": str(timezone.localdate()),
            "propietario": self.propietario.pk, "creado_por": self.otro.pk,
        }, format="json")
        self.assertEqual(mascota.status_code, 201, mascota.data)
        mascota_id = mascota.data["id"]
        self.assertEqual(mascota.data["creado_por"], self.usuario.pk)
        cita = self.client.post("/api/citas/", {
            "mascota": mascota_id, "fecha_hora": self.fecha.isoformat(),
            "motivo": "Control", "estado": "atendida", "creado_por": self.otro.pk,
        }, format="json")
        self.assertEqual(cita.status_code, 201, cita.data)
        cita_id = cita.data["id"]
        self.assertEqual((cita.data["estado"], cita.data["creado_por"]),
                         ("programada", self.usuario.pk))
        respuesta = self.client.patch(f"/api/citas/{cita_id}/", {
            "motivo": "Seguimiento", "estado": "atendida", "creado_por": self.otro.pk,
        }, format="json")
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual((respuesta.data["estado"], respuesta.data["creado_por"]),
                         ("programada", self.usuario.pk))
        self.assertEqual(self.client.patch(f"/api/mascotas/{mascota_id}/", {
            "raza": "Mestiza", "creado_por": self.otro.pk,
        }, format="json").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/citas/{cita_id}/").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/mascotas/{mascota_id}/").status_code, 204)

    def test_superusuario_ajeno_no_puede_modificar_eliminar_ni_cancelar(self):
        cita = self.cita()
        self.autenticar("otro")
        for ruta in (f"/api/propietarios/{self.propietario.pk}/",
                     f"/api/mascotas/{self.mascota.pk}/", f"/api/citas/{cita.pk}/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.patch(ruta, {"nombre": "Alterado"}, format="json").status_code, 403)
                self.assertEqual(self.client.delete(ruta).status_code, 403)
        self.assertEqual(self.client.post(f"/api/citas/{cita.pk}/cancelar/").status_code, 403)
        self.propietario.refresh_from_db()
        self.assertEqual(self.propietario.nombre, "Carlos Martínez")

    def test_eliminaciones_protegidas(self):
        cita = self.cita()
        self.autenticar()
        for ruta in (f"/api/propietarios/{self.propietario.pk}/",
                     f"/api/mascotas/{self.mascota.pk}/"):
            respuesta = self.client.delete(ruta)
            self.assertEqual(respuesta.status_code, 400, respuesta.data)
            self.assertIn("registros relacionados", str(respuesta.data))
        self.assertTrue(Cita.objects.filter(pk=cita.pk).exists())

    def test_paginacion_y_busqueda_de_propietarios(self):
        self.autenticar()
        for i in range(11):
            Propietario.objects.create(nombre=f"Ana {i}", documento=f"ANA-{i}",
                                       telefono="3001234567", creado_por=self.usuario)
        Propietario.objects.create(nombre="Ajeno", documento="AJENO", telefono="123", creado_por=self.otro)
        pagina = self.client.get("/api/propietarios/")
        self.assertEqual(pagina.data["count"], 12)
        self.assertEqual(len(pagina.data["results"]), 10)
        self.assertIsNotNone(pagina.data["next"])
        segunda = self.client.get("/api/propietarios/?page=2")
        self.assertEqual(len(segunda.data["results"]), 2)
        filtrada = self.client.get("/api/propietarios/?search=DOC-1")
        self.assertEqual(filtrada.data["count"], 1)
        self.assertEqual(filtrada.data["results"][0]["id"], self.propietario.pk)

    def test_busqueda_y_filtro_mascotas(self):
        self.autenticar()
        Mascota.objects.create(nombre="Luna", especie="gato", raza="Persa",
            fecha_nacimiento=timezone.localdate(), propietario=self.propietario,
            creado_por=self.otro)
        respuesta = self.client.get("/api/mascotas/?especie=perro&search=labrador")
        self.assertEqual(respuesta.data["count"], 1)
        self.assertEqual(respuesta.data["results"][0]["id"], self.mascota.pk)
        self.assertEqual(self.client.get("/api/mascotas/?especie=gato").data["count"], 0)

    def test_filtros_fechas_bogota_y_ordenacion_estable(self):
        self.autenticar()
        bogota = ZoneInfo("America/Bogota")
        fecha_local = (timezone.now() + timedelta(days=7)).astimezone(bogota).date()
        instante = timezone.datetime.combine(fecha_local, timezone.datetime.min.time(), tzinfo=bogota)
        cita_1 = self.cita(fecha_hora=instante + timedelta(hours=1), costo=Decimal("20.00"))
        cita_2 = self.cita(fecha_hora=instante + timedelta(hours=2), costo=Decimal("20.00"))
        cita_3 = self.cita(fecha_hora=instante - timedelta(hours=1), costo=Decimal("10.00"))
        ruta = (f"/api/citas/?fecha_hora__date__gte={fecha_local}"
                f"&fecha_hora__date__lte={fecha_local}&mascota={self.mascota.pk}"
                "&estado=programada&search=vacunación&ordering=-costo")
        respuesta = self.client.get(ruta)
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual([item["id"] for item in respuesta.data["results"]],
                         [cita_1.pk, cita_2.pk])
        self.assertNotIn(cita_3.pk, [item["id"] for item in respuesta.data["results"]])
        descendente = self.client.get("/api/citas/?ordering=-fecha_hora")
        self.assertEqual([item["id"] for item in descendente.data["results"]],
                         [cita_2.pk, cita_1.pk, cita_3.pk])

    def test_historial_paginado_todos_estados_solo_propios_y_vacio(self):
        self.autenticar()
        vacia = Mascota.objects.create(nombre="Sin citas", especie="ave",
            fecha_nacimiento=timezone.localdate(), propietario=self.propietario,
            creado_por=self.usuario)
        self.assertEqual(self.client.get(f"/api/mascotas/{vacia.pk}/historial/").data,
                         {"count": 0, "next": None, "previous": None, "results": []})
        self.assertEqual(self.client.get("/api/mascotas/999999/historial/").status_code, 404)
        for i in range(24):
            self.cita(fecha_hora=self.fecha + timedelta(hours=i),
                      estado=("programada", "atendida", "cancelada")[i % 3],
                      creado_por=self.usuario if i % 2 else self.otro)
        primera = self.client.get(f"/api/mascotas/{self.mascota.pk}/historial/")
        segunda = self.client.get(f"/api/mascotas/{self.mascota.pk}/historial/?page=2")
        self.assertEqual((primera.data["count"], len(primera.data["results"]),
                          len(segunda.data["results"])), (12, 10, 2))
        self.assertEqual({item["estado"] for item in primera.data["results"]},
                         {"programada", "atendida", "cancelada"})
        self.assertEqual({item["creado_por"] for item in primera.data["results"]},
                         {self.usuario.pk})

    def test_cancelacion_y_estados_no_permitidos(self):
        cita = self.cita()
        atendida = self.cita(fecha_hora=self.fecha + timedelta(days=1), estado="atendida")
        self.autenticar()
        ruta = f"/api/citas/{cita.pk}/cancelar/"
        self.assertEqual(self.client.post(ruta, {}, format="json").data["estado"], "cancelada")
        repetida = self.client.post(ruta, {}, format="json")
        self.assertEqual(repetida.status_code, 400)
        self.assertIn("estado", repetida.data)
        self.assertEqual(self.client.post(f"/api/citas/{atendida.pk}/cancelar/").status_code, 400)
        self.assertEqual(self.client.post("/api/citas/999999/cancelar/").status_code, 404)
        cita.refresh_from_db()
        self.assertEqual((cita.estado, cita.motivo), ("cancelada", "Vacunación anual"))

    def test_conflictos_de_integridad_y_transaccion_limpia(self):
        self.autenticar()
        with patch.object(PropietarioSerializer, "validate_documento", lambda _s, valor: valor):
            respuesta = self.client.post("/api/propietarios/", {
                "nombre": "Duplicado", "documento": "DOC-1", "telefono": "3001234567",
            }, format="json")
        self.assertEqual(respuesta.status_code, 400, respuesta.data)
        self.assertIn("documento", respuesta.data)
        cita = self.cita()
        with patch.object(CitaSerializer, "validate", lambda _s, attrs: attrs):
            respuesta = self.client.post("/api/citas/", {
                "mascota": self.mascota.pk, "fecha_hora": cita.fecha_hora.isoformat(),
                "motivo": "Duplicada",
            }, format="json")
        self.assertEqual(respuesta.status_code, 400, respuesta.data)
        self.assertIn("fecha_hora", respuesta.data)
        self.assertEqual(self.client.get("/api/citas/").data["count"], 1)

    def test_esquema_documenta_crud_acciones_y_bearer(self):
        respuesta = self.client.get("/api/schema/?format=json")
        self.assertEqual(respuesta.status_code, 200)
        esquema = respuesta.json()
        self.assertIn("firebaseBearer", esquema["components"]["securitySchemes"])
        rutas = esquema["paths"]
        for recurso in ("propietarios", "mascotas", "citas"):
            self.assertTrue({"get", "post"}.issubset(rutas[f"/api/{recurso}/"]))
            self.assertTrue({"get", "put", "patch", "delete"}.issubset(
                rutas[f"/api/{recurso}/{{id}}/"]))
            self.assertNotIn({}, rutas[f"/api/{recurso}/"]["get"]["security"])
            self.assertNotIn({}, rutas[f"/api/{recurso}/"]["post"]["security"])
        historial = rutas["/api/mascotas/{id}/historial/"]["get"]
        self.assertEqual(historial["responses"]["200"]["content"]["application/json"]
                         ["schema"]["$ref"], "#/components/schemas/PaginaHistorialCitas")
        cancelar = rutas["/api/citas/{id}/cancelar/"]["post"]
        self.assertEqual(cancelar["responses"]["200"]["content"]["application/json"]
                         ["schema"]["$ref"], "#/components/schemas/CitaRespuesta")
        self.assertTrue({"400", "401", "403", "404", "503"}.issubset(cancelar["responses"]))


class ConcurrenciaCitasTests(TransactionTestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(username="concurrente")
        IdentidadFirebase.objects.create(usuario=self.usuario, firebase_uid="uid-concurrente")
        propietario = Propietario.objects.create(nombre="Ana", documento="CONC-1",
            telefono="3001234567", creado_por=self.usuario)
        mascota = Mascota.objects.create(nombre="Max", especie="perro",
            fecha_nacimiento=timezone.localdate(), propietario=propietario,
            creado_por=self.usuario)
        self.cita = Cita.objects.create(mascota=mascota,
            fecha_hora=timezone.now() + timedelta(days=2), motivo="Control",
            creado_por=self.usuario)
        parche = patch("usuarios.authentication.verificar_token", return_value=({
            "uid": "uid-concurrente", "sub": "uid-concurrente", "aud": "prueba",
            "iss": "https://securetoken.google.com/prueba",
            "firebase": {"sign_in_provider": "google.com"},
        }, "prueba"))
        parche.start()
        self.addCleanup(parche.stop)

    def peticiones_paralelas(self, operaciones):
        barrera = Barrier(len(operaciones))

        def ejecutar(operacion):
            from django.db import connections
            connections.close_all()
            cliente = APIClient()
            cliente.credentials(HTTP_AUTHORIZATION="Bearer concurrente")
            barrera.wait(timeout=10)
            try:
                return operacion(cliente)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=len(operaciones)) as ejecutor:
            return list(ejecutor.map(ejecutar, operaciones))

    def test_dos_cancelaciones_concurrentes_solo_una_tiene_exito(self):
        ruta = f"/api/citas/{self.cita.pk}/cancelar/"
        resultados = self.peticiones_paralelas([
            lambda cliente: cliente.post(ruta, {}, format="json").status_code,
            lambda cliente: cliente.post(ruta, {}, format="json").status_code,
        ])
        self.assertEqual(sorted(resultados), [200, 400])
        self.cita.refresh_from_db()
        self.assertEqual(self.cita.estado, "cancelada")

    def test_patch_concurrente_no_restaura_estado(self):
        ruta = f"/api/citas/{self.cita.pk}/"
        resultados = self.peticiones_paralelas([
            lambda cliente: cliente.post(ruta + "cancelar/", {}, format="json").status_code,
            lambda cliente: cliente.patch(ruta, {"motivo": "Seguimiento", "estado": "programada"},
                                         format="json").status_code,
        ])
        self.assertEqual(sorted(resultados), [200, 200])
        self.cita.refresh_from_db()
        self.assertEqual((self.cita.estado, self.cita.motivo), ("cancelada", "Seguimiento"))


class RegresionesAuditoriaTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(username="auditoria")
        self.propietario = Propietario.objects.create(
            nombre="Ana", documento="AUD-1", telefono="123", creado_por=self.usuario,
        )
        self.mascota = Mascota.objects.create(
            nombre="Luna", especie="gato", fecha_nacimiento=timezone.localdate(),
            propietario=self.propietario, creado_por=self.usuario,
        )
        self.cita = Cita.objects.create(
            mascota=self.mascota, fecha_hora=timezone.now() + timedelta(days=2),
            motivo="Control", creado_por=self.usuario,
        )

    def test_nombre_alternativo_en_los_tres_serializadores(self):
        for nombre in ("", "   "):
            self.usuario.first_name = nombre
            for clase, objeto in (
                (PropietarioSerializer, self.propietario),
                (MascotaSerializer, self.mascota), (CitaSerializer, self.cita),
            ):
                with self.subTest(serializador=clase.__name__, nombre=nombre):
                    serializer = clase(objeto)
                    self.assertEqual(serializer.data["creador_nombre"], "Usuario")
                    self.assertEqual(serializer.fields["creador_nombre"].source,
                                     "creado_por.get_full_name")
                    self.assertTrue(serializer.fields["creador_nombre"].read_only)

    def test_admin_no_restaura_cancelacion_desde_instancia_obsoleta(self):
        Cita.objects.filter(pk=self.cita.pk).update(estado="cancelada")
        self.cita.motivo = "Seguimiento"
        peticion = RequestFactory().post("/admin/")
        peticion.user = self.usuario
        admin.site._registry[Cita].save_model(peticion, self.cita, None, change=True)
        self.cita.refresh_from_db()
        self.assertEqual(self.cita.estado, "cancelada")
        self.assertEqual(self.cita.motivo, "Seguimiento")
        self.assertEqual(self.cita.creado_por_id, self.usuario.pk)

    def test_openapi_limites_errores_y_ejemplos(self):
        import re
        from drf_spectacular.validation import validate_schema

        esquema = APIClient().get("/api/schema/?format=json").json()
        validate_schema(esquema)
        costo = esquema["components"]["schemas"]["CitaRespuesta"]["properties"]["costo"]
        self.assertEqual(costo["type"], "string")
        self.assertIsNone(re.fullmatch(costo["pattern"], "-1.00"))
        self.assertIsNotNone(re.fullmatch(costo["pattern"], "9999999999.99"))
        for recurso in ("propietarios", "mascotas", "citas"):
            operaciones = esquema["paths"][f"/api/{recurso}/"]
            self.assertIn("400", operaciones["get"]["responses"])
            self.assertTrue(operaciones["post"]["requestBody"]["content"]
                            ["application/json"].get("examples"))
            self.assertTrue(operaciones["post"]["responses"]["201"]["content"]
                            ["application/json"].get("examples"))

    def formulario_cita(self, estado, token=None):
        from .admin import FormularioCitaAdmin

        if token is None:
            token = FormularioCitaAdmin(instance=self.cita).initial["estado_original"]
        return FormularioCitaAdmin(data={
            "mascota": self.mascota.pk, "fecha_hora": self.cita.fecha_hora.isoformat(),
            "motivo": "Seguimiento", "estado": estado, "costo": "1.00",
            "estado_original": token,
        }, instance=Cita.objects.get(pk=self.cita.pk))

    def guardar_formulario(self, formulario):
        self.assertTrue(formulario.is_valid(), formulario.errors)
        peticion = RequestFactory().post("/admin/")
        peticion.user = self.usuario
        admin.site._registry[Cita].save_model(
            peticion, formulario.save(commit=False), formulario, change=True,
        )
        self.cita.refresh_from_db()

    def test_formulario_antiguo_conserva_cancelacion_y_edita_motivo(self):
        from .admin import FormularioCitaAdmin

        token = FormularioCitaAdmin(instance=self.cita).initial["estado_original"]
        Cita.objects.filter(pk=self.cita.pk).update(estado="cancelada")
        self.guardar_formulario(self.formulario_cita("programada", token))
        self.assertEqual((self.cita.estado, self.cita.motivo), ("cancelada", "Seguimiento"))

    def test_admin_permite_atencion_intencionada(self):
        self.guardar_formulario(self.formulario_cita("atendida"))
        self.assertEqual(self.cita.estado, "atendida")

    def test_admin_rechaza_transicion_si_estado_cambio(self):
        from .admin import FormularioCitaAdmin

        token = FormularioCitaAdmin(instance=self.cita).initial["estado_original"]
        Cita.objects.filter(pk=self.cita.pk).update(estado="cancelada")
        formulario = self.formulario_cita("atendida", token)
        self.assertFalse(formulario.is_valid())
        self.assertIn("estado", formulario.errors)
        self.cita.refresh_from_db()
        self.assertEqual(self.cita.estado, "cancelada")

    def test_admin_rechaza_reapertura_y_firma_alterada(self):
        Cita.objects.filter(pk=self.cita.pk).update(estado="cancelada")
        self.cita.refresh_from_db()
        formulario = self.formulario_cita("programada")
        self.assertFalse(formulario.is_valid())
        self.assertIn("estado", formulario.errors)
        for token in ("", "firma-ficticia"):
            with self.subTest(token=token):
                formulario = self.formulario_cita("cancelada", token)
                self.assertFalse(formulario.is_valid())
                self.assertIn("__all__", formulario.errors)

    def test_admin_https_csrf_y_formulario_obsoleto_completo(self):
        administrador = get_user_model().objects.create_superuser(
            username="admin-auditoria", password="clave-ficticia", email="admin@example.com",
        )
        cliente = APIClient(enforce_csrf_checks=True)
        cabecera = {"HTTP_HOST": "testserver", "HTTP_X_FORWARDED_PROTO": "https",
                    "HTTP_REFERER": "https://testserver/admin/"}
        with override_settings(**configuracion_seguridad_prueba(False, render=True)), patch(
            "usuarios.authentication.verificar_token", side_effect=AssertionError("No usar Firebase real.")
        ) as verificar:
            self.assertEqual(cliente.get("/admin/login/", **cabecera).status_code, 200)
            self.assertTrue(cliente.cookies["csrftoken"]["secure"])
            token_csrf = cliente.cookies["csrftoken"].value
            credenciales = {"username": administrador.username, "password": "clave-ficticia",
                            "csrfmiddlewaretoken": token_csrf, "next": "/admin/"}
            rechazada = cliente.post("/admin/login/", credenciales,
                                     HTTP_ORIGIN="https://no-autorizado.example", **cabecera)
            self.assertEqual(rechazada.status_code, 403)
            ingreso = cliente.post("/admin/login/", credenciales, **cabecera)
            self.assertEqual(ingreso.status_code, 302)
            self.assertTrue(cliente.cookies["sessionid"]["secure"])
            ruta = f"/admin/veterinaria/cita/{self.cita.pk}/change/"
            pagina = cliente.get(ruta, **cabecera)
            self.assertEqual(pagina.status_code, 200)
            original = pagina.context["adminform"].form.initial["estado_original"]
            Cita.objects.filter(pk=self.cita.pk).update(estado="cancelada")
            fecha = timezone.localtime(self.cita.fecha_hora)
            respuesta = cliente.post(ruta, {
                "mascota": self.mascota.pk, "fecha_hora_0": str(fecha.date()),
                "fecha_hora_1": fecha.strftime("%H:%M:%S"), "motivo": "Revisión administrativa",
                "estado": "programada", "costo": "0.00", "estado_original": original,
                "csrfmiddlewaretoken": cliente.cookies["csrftoken"].value, "_save": "Guardar",
            }, **cabecera)
            self.assertEqual(respuesta.status_code, 302)
            verificar.assert_not_called()
        self.cita.refresh_from_db()
        self.assertEqual(self.cita.estado, "cancelada")
        self.assertEqual(self.cita.motivo, "Revisión administrativa")
        self.assertEqual(self.cita.creado_por_id, self.usuario.pk)

    def test_integridad_inesperada_no_se_oculta(self):
        from types import SimpleNamespace
        from .views import convertir_conflicto_integridad

        for sqlstate in ("23503", "23505", "23514", None):
            with self.subTest(sqlstate=sqlstate):
                causa = Exception("Error ficticio")
                causa.sqlstate = sqlstate
                causa.diag = SimpleNamespace(table_name="veterinaria_cita", constraint_name="desconocida")
                error = IntegrityError("Error ficticio")
                error.__cause__ = causa
                with self.assertRaises(IntegrityError) as resultado:
                    convertir_conflicto_integridad(error)
                self.assertIs(resultado.exception, error)


class RelacionesConcurrentesAuditoriaTests(TransactionTestCase):
    def setUp(self):
        from django.db import connection

        self.assertEqual(connection.vendor, "postgresql")
        self.usuario = get_user_model().objects.create_user(username="auditoria-relaciones")
        self.propietario = Propietario.objects.create(
            nombre="Ana", documento="REL-1", telefono="123", creado_por=self.usuario,
        )
        self.mascota = Mascota.objects.create(
            nombre="Luna", especie="gato", fecha_nacimiento=timezone.localdate(),
            propietario=self.propietario, creado_por=self.usuario,
        )
        self.client = APIClient()
        # Estas pruebas aíslan integridad; la suite original prueba Firebase con mocks.
        self.client.force_authenticate(self.usuario)

    def eliminar_en_otra_conexion(self, objeto):
        from django.db import connections, connection

        def eliminar():
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET lock_timeout = '3s'")
                type(objeto).objects.get(pk=objeto.pk).delete()
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=1) as ejecutor:
            ejecutor.submit(eliminar).result(timeout=10)

    def comprobar_relacion_eliminada(self, recurso, actualizar):
        if recurso == "citas":
            relacionado = self.mascota
            clase = CitaSerializer
            campo = "mascota"
            datos = {campo: relacionado.pk, "fecha_hora":
                     (timezone.now() + timedelta(days=2)).isoformat(), "motivo": "Control"}
            if actualizar:
                otra = Mascota.objects.create(
                    nombre="Sol", especie="perro", fecha_nacimiento=timezone.localdate(),
                    propietario=self.propietario, creado_por=self.usuario,
                )
                instancia = Cita.objects.create(
                    mascota=otra, fecha_hora=timezone.now() + timedelta(days=3),
                    motivo="Original", creado_por=self.usuario,
                )
        else:
            relacionado = Propietario.objects.create(
                nombre="Otro", documento="REL-2", telefono="456", creado_por=self.usuario,
            )
            clase = MascotaSerializer
            campo = "propietario"
            datos = {campo: relacionado.pk, "nombre": "Nueva", "especie": "ave",
                     "fecha_nacimiento": str(timezone.localdate())}
            if actualizar:
                instancia = self.mascota
        validar = clase.validate

        def validar_y_eliminar(serializer, attrs):
            resultado = validar(serializer, attrs)
            self.eliminar_en_otra_conexion(relacionado)
            return resultado

        ruta = f"/api/{recurso}/"
        if actualizar:
            ruta += f"{instancia.pk}/"
        with patch.object(clase, "validate", validar_y_eliminar):
            metodo = self.client.patch if actualizar else self.client.post
            respuesta = metodo(ruta, datos, format="json")
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(campo, respuesta.data)
        if actualizar:
            instancia.refresh_from_db()
            self.assertNotEqual(getattr(instancia, campo + "_id"), relacionado.pk)
        # La conexión debe seguir siendo utilizable después del rollback.
        self.assertEqual(self.client.get(f"/api/{recurso}/").status_code, 200)

    def test_crear_cita_con_mascota_eliminada(self):
        self.comprobar_relacion_eliminada("citas", False)

    def test_actualizar_cita_con_mascota_eliminada(self):
        self.comprobar_relacion_eliminada("citas", True)

    def test_crear_mascota_con_propietario_eliminado(self):
        self.comprobar_relacion_eliminada("mascotas", False)

    def test_actualizar_mascota_con_propietario_eliminado(self):
        self.comprobar_relacion_eliminada("mascotas", True)

    def test_fk_diferida_cita_se_traduce_despues_del_rollback(self):
        from .views import RecursoVeterinarioViewSet

        # Sin la defensa preventiva, comprobar también el fallo diferido al COMMIT.
        with patch.object(RecursoVeterinarioViewSet, "bloquear_relaciones", return_value=None):
            self.comprobar_relacion_eliminada("citas", False)

    def test_fk_diferida_propietario_se_traduce_despues_del_rollback(self):
        from .views import RecursoVeterinarioViewSet

        with patch.object(RecursoVeterinarioViewSet, "bloquear_relaciones", return_value=None):
            self.comprobar_relacion_eliminada("mascotas", True)

    def test_eliminacion_espera_a_creacion_y_devuelve_400(self):
        from django.db import connection, connections
        from threading import Event
        from .views import RecursoVeterinarioViewSet

        bloqueo = Event()
        iniciado = Event()
        terminar = Event()
        pid_eliminacion = []
        bloquear = RecursoVeterinarioViewSet.bloquear_relaciones

        def esperar_con_relacion_bloqueada(view, serializer):
            bloquear(view, serializer)
            bloqueo.set()
            self.assertTrue(terminar.wait(timeout=10))

        def crear():
            try:
                cliente = APIClient()
                cliente.force_authenticate(self.usuario)
                return cliente.post("/api/citas/", {
                    "mascota": self.mascota.pk,
                    "fecha_hora": (timezone.now() + timedelta(days=2)).isoformat(),
                    "motivo": "Control",
                }, format="json")
            finally:
                connections.close_all()

        def eliminar():
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET lock_timeout = '5s'")
                    cursor.execute("SELECT pg_backend_pid()")
                    pid_eliminacion.append(cursor.fetchone()[0])
                iniciado.set()
                cliente = APIClient()
                cliente.force_authenticate(self.usuario)
                return cliente.delete(f"/api/mascotas/{self.mascota.pk}/")
            finally:
                connections.close_all()

        with patch.object(RecursoVeterinarioViewSet, "bloquear_relaciones", esperar_con_relacion_bloqueada):
            with ThreadPoolExecutor(max_workers=2) as ejecutor:
                futuro_crear = ejecutor.submit(crear)
                try:
                    self.assertTrue(bloqueo.wait(timeout=5))
                    futuro_eliminar = ejecutor.submit(eliminar)
                    self.assertTrue(iniciado.wait(timeout=5))
                    # Observar una espera real de PostgreSQL, no asumir concurrencia por un sleep.
                    import time
                    limite = time.monotonic() + 3
                    bloqueado = False
                    while time.monotonic() < limite:
                        with connection.cursor() as cursor:
                            cursor.execute("SELECT cardinality(pg_blocking_pids(%s))", [pid_eliminacion[0]])
                            bloqueado = cursor.fetchone()[0] > 0
                        if bloqueado:
                            break
                        time.sleep(0.01)
                    self.assertTrue(bloqueado, "DELETE debe esperar al bloqueo de la relación.")
                finally:
                    terminar.set()
                self.assertEqual(futuro_crear.result(timeout=10).status_code, 201)
                self.assertEqual(futuro_eliminar.result(timeout=10).status_code, 400)
        self.assertTrue(Mascota.objects.filter(pk=self.mascota.pk).exists())
        self.assertEqual(Cita.objects.count(), 1)


def configuracion_seguridad_prueba(debug, render=False):
    """Cargar settings con datos ficticios, sin consultar .env ni conectarse a PostgreSQL."""
    import os
    import runpy
    from pathlib import Path

    entorno = {
        "DEBUG": str(debug), "RENDER": "true" if render else "false",
        "SECRET_KEY": "clave-ficticia-exclusiva-para-pruebas-de-configuracion-123456789",
        "DATABASE_URL": "postgresql://ficticio:ficticio@localhost/ficticia",
        "ALLOWED_HOSTS": "testserver", "CORS_ALLOWED_ORIGINS": "https://frontend.example",
        "CSRF_TRUSTED_ORIGINS": "https://frontend.example",
    }
    with patch.dict(os.environ, entorno, clear=True), patch("dotenv.load_dotenv", return_value=False):
        valores = runpy.run_path(str(Path(__file__).resolve().parents[1] / "config/settings.py"))
    claves = ("DEBUG", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE", "SECURE_SSL_REDIRECT",
              "SECURE_PROXY_SSL_HEADER", "SECURE_HSTS_SECONDS", "SECURE_HSTS_PRELOAD",
              "SECURE_HSTS_INCLUDE_SUBDOMAINS", "ALLOWED_HOSTS", "CORS_ALLOWED_ORIGINS",
              "CSRF_TRUSTED_ORIGINS")
    from django.conf import global_settings
    return {clave: valores.get(clave, getattr(global_settings, clave, None)) for clave in claves}


class SeguridadConfiguracionAuditoriaTests(SimpleTestCase):
    def test_cookies_y_http_local(self):
        from django.http import HttpResponse
        from django.middleware.security import SecurityMiddleware

        valores = configuracion_seguridad_prueba(True)
        self.assertFalse(valores["SESSION_COOKIE_SECURE"])
        self.assertFalse(valores["CSRF_COOKIE_SECURE"])
        self.assertEqual(valores["SECURE_HSTS_SECONDS"], 0)
        with override_settings(**valores):
            respuesta = SecurityMiddleware(lambda r: HttpResponse("ok"))(RequestFactory().get("/"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn("Strict-Transport-Security", respuesta)

    def test_produccion_sin_proxy_no_confia_en_cabecera_del_cliente(self):
        from django.http import HttpResponse
        from django.middleware.security import SecurityMiddleware

        valores = configuracion_seguridad_prueba(False)
        self.assertTrue(valores["SESSION_COOKIE_SECURE"])
        self.assertTrue(valores["CSRF_COOKIE_SECURE"])
        self.assertIsNone(valores["SECURE_PROXY_SSL_HEADER"])
        with override_settings(**valores):
            peticion = RequestFactory().get("/api/", HTTP_X_FORWARDED_PROTO="https")
            respuesta = SecurityMiddleware(lambda r: HttpResponse("ok"))(peticion)
        self.assertEqual(respuesta.status_code, 301)
        self.assertEqual(respuesta["Location"], "https://testserver/api/")

    def test_render_reconoce_https_sin_bucle_y_hsts_limitado(self):
        from django.http import HttpResponse
        from django.middleware.security import SecurityMiddleware

        valores = configuracion_seguridad_prueba(False, render=True)
        self.assertTrue(valores["SESSION_COOKIE_SECURE"])
        self.assertTrue(valores["CSRF_COOKIE_SECURE"])
        self.assertFalse(valores["SECURE_SSL_REDIRECT"])
        self.assertFalse(valores["SECURE_HSTS_PRELOAD"])
        self.assertFalse(valores["SECURE_HSTS_INCLUDE_SUBDOMAINS"])
        self.assertEqual(valores["CORS_ALLOWED_ORIGINS"], ["https://frontend.example"])
        self.assertEqual(valores["CSRF_TRUSTED_ORIGINS"], ["https://frontend.example"])
        with override_settings(**valores):
            peticion = RequestFactory().get("/api/", HTTP_X_FORWARDED_PROTO="https")
            self.assertTrue(peticion.is_secure())
            respuesta = SecurityMiddleware(lambda r: HttpResponse("ok"))(peticion)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Strict-Transport-Security"], "max-age=3600")

    def test_gitignore_protege_secretos_sin_excluir_archivos_publicos(self):
        import subprocess
        from pathlib import Path

        ignorados = [
            "backend/.env", "backend/.env.production", "backend/.venv/probe", "venv/probe",
            "backend/__pycache__/prueba.pyc", "backend/prueba.pyc", "backend/prueba.pyo",
            "backend/db.sqlite3", "backend/db.sqlite3-journal", "backend/db.sqlite3-wal",
            "backend/db.sqlite3-shm", "backend/staticfiles/probe", "staticfiles/probe",
            "firebase-adminsdk-prueba.json", "prueba-firebase-adminsdk-123.json",
            "service-account-prueba.json", "serviceAccountKey.json", "credentials.json",
            "privada.pem", "privada.key", "privada.p12", "privada.pfx", "id_rsa", "id_ed25519",
            "respaldo.sql", "respaldo.sql.gz", "respaldo.dump",
        ]
        publicos = ["backend/.env.example", "backend/veterinaria/migrations/0001_initial.py",
                    "backend/veterinaria/tests.py", "colecciones/clinica/prueba.bru", "firebase.json"]
        resultado = subprocess.run(
            ["git", "check-ignore", "--no-index", "-z", "--stdin"],
            input=("\0".join(ignorados + publicos) + "\0").encode(), capture_output=True,
            cwd=Path(__file__).resolve().parents[2], check=False,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(set(resultado.stdout.decode().rstrip("\0").split("\0")), set(ignorados))
