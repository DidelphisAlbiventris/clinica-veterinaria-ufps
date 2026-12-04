Contrato de API — Clínica Veterinaria
Versión: 2.0.0 (cambio local, sin desplegar)
Estado: aislamiento implementado y probado localmente. El backend desplegado (commit `b670df4`) conserva el contrato 1.0.0; sus comprobaciones en producción no certifican este cambio. Escrituras veterinarias y evidencias Bruno en producción pendientes.
Fuente de requisitos: docs/REQUISITOS.md.

Este documento define la interfaz acordada entre el backend Django REST Framework y el frontend React. El contrato 2.0.0 cambia la autorización, no las rutas ni métodos. El equipo aprobó aislamiento tras la revisión del profesor; sustituye las lecturas públicas originales. Los resultados de la sección 13 describen el contrato anterior, no certifican este cambio ni su despliegue.
1. Conexión
Entorno	URL base del backend
Local	http://127.0.0.1:8000
Producción	https://clinica-veterinaria-api-bn5b.onrender.com


Todas las rutas REST comienzan con /api/ y terminan con /. La raíz del sitio `/` devuelve 404 intencionalmente: la raíz de la API es `/api/`. Swagger está en [producción](https://clinica-veterinaria-api-bn5b.onrender.com/api/docs/) y el esquema OpenAPI en [producción](https://clinica-veterinaria-api-bn5b.onrender.com/api/schema/).
- Formato de peticiones y respuestas: JSON (salvo respuestas sin cuerpo y esquema OpenAPI).
- Content-Type: application/json para peticiones con cuerpo JSON.
- Codificación UTF-8.
- Fechas: YYYY-MM-DD.
- Fechas y horas: ISO 8601 con desplazamiento horario explícito recomendado (-05:00 para Bogotá).
- Identificadores: enteros positivos.
- Costos: cadenas decimales con dos decimales, en COP.
- En React, configurar VITE_API_URL con la URL base, sin /api/ final. Es una convención propuesta para ambos integrantes.
2. Autenticación
El frontend inicia sesión con Google mediante Firebase Authentication. Para operaciones protegidas, obtiene el ID token de Firebase del usuario actual (no el access token de Google) y lo envía así:
Authorization: Bearer ID_TOKEN
No existe un endpoint de inicio de sesión propio. El backend verifica el token y resuelve al usuario local de Django mediante IdentidadFirebase.
- Todas las consultas y escrituras veterinarias, /api/ y /api/yo/ requieren Authorization Bearer. Lecturas limitadas a registros propios.
- Crear, editar, eliminar, cancelar y consultar /api/yo/ requiere token válido.
- Un token inválido o vencido genera 401; también se rechaza si se envía a Swagger/OpenAPI aunque esas rutas permitan acceso anónimo.
- El frontend debe obtener un token vigente mediante el SDK de Firebase (getIdToken()); no registrar tokens en consola, URLs o repositorios.
- No enviar firebase_uid ni datos de identidad en los cuerpos de los recursos.
- Las cookies de Django Admin y la autenticación básica no son mecanismos de escritura de esta API.
Ejemplo de petición desde React (asumiendo que auth es la instancia Firebase Auth configurada por el frontend):
const baseUrl = import.meta.env.VITE_API_URL;
const token = await auth.currentUser.getIdToken();
const response = await fetch(`${baseUrl}/api/yo/`, {
  headers: { Authorization: `Bearer ${token}` },
});
if (!response.ok) throw new Error(`HTTP ${response.status}`);
const usuario = await response.json();
3. Usuario autenticado
GET /api/yo/ — requiere autenticación.

Respuesta 200:
{
  "id": 3,
  "nombre": "Usuario de prueba",
  "correo": "usuario.prueba@example.com"
}
id corresponde al usuario interno Django, no al UID de Firebase. Comparar este valor con creado_por para mostrar u ocultar controles de edición, eliminación y cancelación. El backend siempre comprueba los permisos independientemente de la interfaz.
4. Endpoints
Método	Ruta	Acceso	Éxito
GET	/api/	Autenticado, propio	200
GET	/api/propietarios/	Autenticado, propio	200
POST	/api/propietarios/	Autenticado	201
GET	/api/propietarios/{id}/	Autenticado, propio	200
PUT / PATCH	/api/propietarios/{id}/	Creador	200
DELETE	/api/propietarios/{id}/	Creador	204
GET	/api/mascotas/	Autenticado, propio	200
POST	/api/mascotas/	Autenticado	201
GET	/api/mascotas/{id}/	Autenticado, propio	200
PUT / PATCH	/api/mascotas/{id}/	Creador	200
DELETE	/api/mascotas/{id}/	Creador	204
GET	/api/mascotas/{id}/historial/	Autenticado, propio	200
GET	/api/citas/	Autenticado, propio	200
POST	/api/citas/	Autenticado	201
GET	/api/citas/{id}/	Autenticado, propio	200
PUT / PATCH	/api/citas/{id}/	Creador	200
DELETE	/api/citas/{id}/	Creador	204
POST	/api/citas/{id}/cancelar/	Creador	200
GET	/api/yo/	Autenticado	200
GET	/api/docs/	Público	200
GET	/api/schema/	Público	200


{id} es la clave primaria del recurso solicitado. La administración tradicional está en /admin/ y no forma parte del CRUD REST.
4.1. Convenciones de escritura
- POST crea y devuelve el recurso completo (201).
- PUT actualiza el recurso y exige los campos obligatorios editables.
- PATCH actualiza únicamente los campos enviados, conservando los omitidos.
- DELETE devuelve 204 sin cuerpo; no intentar convertir esa respuesta a JSON.
- Los campos de solo lectura no deben incluirse en los cuerpos de escritura. Si se envían, no pueden modificar el valor administrado por el servidor.
- Las relaciones se envían mediante identificadores enteros, no objetos anidados.
- creado_por se asigna automáticamente a partir del usuario autenticado y no cambia en actualizaciones.
5. Propietarios
Ruta base: /api/propietarios/.
Campo	Tipo JSON	Obligatorio al crear	Restricción
id	integer	No	Solo lectura
nombre	string	Sí	Máx. 150 caracteres, no vacío
documento	string	Sí	Máx. 30 caracteres, único
telefono	string	Sí	Máx. 20 caracteres; dígitos y separadores telefónicos habituales, sin letras
correo	string	No	Email válido si se proporciona; máx. 254; defecto ""
creado_por	integer	No	Solo lectura
creador_nombre	string	No	Solo lectura


Crear propietario
POST /api/propietarios/
{
  "nombre": "Carlos Martínez",
  "documento": "DOC-000001",
  "telefono": "+57 300 000 0001",
  "correo": "carlos@example.com"
}
Respuesta 201 (misma estructura para detalle y elementos de lista):
{
  "id": 1,
  "nombre": "Carlos Martínez",
  "documento": "DOC-000001",
  "telefono": "+57 300 000 0001",
  "correo": "carlos@example.com",
  "creado_por": 3,
  "creador_nombre": "Usuario de prueba"
}
Actualizar parcialmente
PATCH /api/propietarios/1/
{"telefono": "+57 300 000 0002"}
Devuelve el propietario actualizado. No se puede eliminar un propietario que tenga mascotas asociadas (400).
Búsqueda
GET /api/propietarios/?search=Carlos&page=1

Busca coincidencias parciales en nombre y documento. Orden predeterminado: id ascendente.
6. Mascotas
Ruta base: /api/mascotas/.
Campo	Tipo JSON	Obligatorio al crear	Restricción
id	integer	No	Solo lectura
nombre	string	Sí	Máx. 100 caracteres, no vacío
especie	string	Sí	perro, gato, ave, otro
raza	string	No	Máx. 100; defecto ""
fecha_nacimiento	string (date)	Sí	Fecha válida, no futura
propietario	integer	Sí	ID de propietario existente
propietario_nombre	string	No	Solo lectura
creado_por	integer	No	Solo lectura
creador_nombre	string	No	Solo lectura


Crear mascota
POST /api/mascotas/
{
  "nombre": "Max",
  "especie": "perro",
  "raza": "Labrador",
  "fecha_nacimiento": "2022-05-18",
  "propietario": 1
}
Respuesta 201:
{
  "id": 2,
  "nombre": "Max",
  "especie": "perro",
  "raza": "Labrador",
  "fecha_nacimiento": "2022-05-18",
  "propietario": 1,
  "propietario_nombre": "Carlos Martínez",
  "creado_por": 3,
  "creador_nombre": "Usuario de prueba"
}
Actualizar parcialmente
PATCH /api/mascotas/2/
{"raza": "Mestizo"}
No se puede eliminar una mascota que tenga citas asociadas (400). El propietario debe pertenecer al usuario autenticado. ID ajeno o inexistente: mismo 400 por campo.
Búsqueda y filtro
Parámetro	Valores / alcance
search	Busca en nombre y raza
especie	perro, gato, ave, otro
page	Número de página


GET /api/mascotas/?especie=perro&search=Max&page=1

Orden predeterminado: id ascendente.
7. Citas (recurso principal)
Ruta base: /api/citas/.
Campo	Tipo JSON	Obligatorio al crear	Restricción
id	integer	No	Solo lectura
mascota	integer	Sí	ID de mascota existente
mascota_nombre	string	No	Solo lectura
fecha_hora	string (date-time)	Sí	ISO 8601; futura al crear
motivo	string	Sí	Máx. 500 caracteres, no vacío
estado	string	No	Solo lectura; defecto programada
costo	string decimal	No	COP; de 0.00 a 9999999999.99; defecto 0.00
creado_por	integer	No	Solo lectura
creador_nombre	string	No	Solo lectura


Estados válidos: programada, atendida, cancelada. El frontend puede traducirlos a etiquetas visibles, pero debe utilizar los valores originales en filtros.
Crear cita
POST /api/citas/
{
  "mascota": 2,
  "fecha_hora": "2027-01-15T14:30:00-05:00",
  "motivo": "Vacunación anual",
  "costo": "45000.00"
}
Usar una fecha futura respecto al momento de ejecutar la petición.

Respuesta 201:
{
  "id": 5,
  "mascota": 2,
  "mascota_nombre": "Max",
  "fecha_hora": "2027-01-15T14:30:00-05:00",
  "motivo": "Vacunación anual",
  "estado": "programada",
  "costo": "45000.00",
  "creado_por": 3,
  "creador_nombre": "Usuario de prueba"
}
Actualizar parcialmente
PATCH /api/citas/5/
{"motivo": "Vacunación y revisión general", "costo": "50000.00"}
No enviar estado ni creado_por. La fecha debe ser futura al crear; las citas existentes no se vuelven inválidas únicamente por haber pasado su fecha.

Una mascota no puede tener dos citas programadas en el mismo instante. Citas atendidas o canceladas no intervienen en esta restricción. La mascota debe pertenecer al usuario autenticado. ID ajeno o inexistente: mismo 400 por campo.
Filtros, búsqueda y ordenación
Parámetro	Valores / alcance
estado	programada, atendida, cancelada
mascota	ID de mascota
fecha_hora__date__gte	Fecha inicial inclusiva (YYYY-MM-DD)
fecha_hora__date__lte	Fecha final inclusiva (YYYY-MM-DD)
search	Busca en motivo y nombre de mascota
ordering	fecha_hora, -fecha_hora, costo, -costo; admite combinación separada por comas
page	Número de página


Los filtros de fecha operan en la zona horaria de Bogotá. Orden predeterminado: fecha_hora ascendente, con id como desempate. Las búsquedas son parciales y no distinguen mayúsculas de minúsculas; no se garantiza insensibilidad a tildes.

Ejemplos:
GET /api/citas/?estado=programada
GET /api/citas/?mascota=2
GET /api/citas/?search=vacunación
GET /api/citas/?ordering=-costo
GET /api/citas/?fecha_hora__date__gte=2027-01-01&fecha_hora__date__lte=2027-01-31
GET /api/citas/?estado=programada&ordering=fecha_hora&page=1
Codificar los parámetros mediante URLSearchParams o mecanismo equivalente en el frontend.
7.1. Referencias históricas: salida excepcionalmente nullable

Los registros y sus autorías no cambian en la base. Mascota propia con propietario ajeno: propietario y propietario_nombre son null. Cita propia con mascota ajena: mascota y mascota_nombre son null. Los esquemas MascotaRespuesta y CitaRespuesta describen esta salida; las entradas siguen siendo IDs obligatorios no nulos. PATCH debe reparar una relación histórica ajena, aunque no la envíe inicialmente. Cancelación y eliminación siguen dependiendo del creador y PROTECT.

Búsqueda de citas sin nombres de mascotas ajenas; opciones de relaciones/filtro mascota solo propias. El filtro mascota ajena o inexistente devuelve el mismo 400. Errores globales de unicidad/dependencias no identifican autores ni registros conflictivos.

8. Acciones personalizadas
8.1. Historial de mascota
GET /api/mascotas/{id}/historial/ — autenticado; mascota propia o 404.

Devuelve solo las citas propias de la mascota propia en todos sus estados, con la misma representación de Cita y la paginación del apartado 9. Orden: fecha_hora ascendente, después id. No se limita el total de citas recuperables: recorrer páginas para obtenerlas todas.

Respuesta 200 para una mascota sin citas:
{"count": 0, "next": null, "previous": null, "results": []}
Si la mascota no existe, devuelve 404.
8.2. Cancelar cita
POST /api/citas/{id}/cancelar/ — requiere token del creador de la cita. No requiere cuerpo; puede enviarse {}.

Solo permite programada → cancelada. Devuelve 200 con la cita completa actualizada; no modifica ningún otro campo.
Estado actual	Resultado de cancelar
programada	200, nuevo estado cancelada
atendida	400
cancelada	400


Sin token válido: 401. Si el usuario autenticado no creó la cita: 403. Cita inexistente para una solicitud autenticada: 404.

No existe acción REST para marcar una cita como atendida ni para reabrirla. La gestión administrativa de atención corresponde a Django Admin.
9. Paginación
Las listas de propietarios, mascotas, citas e historial utilizan el formato PageNumberPagination con diez registros por página.
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "nombre": "Carlos Martínez",
      "documento": "DOC-000001",
      "telefono": "+57 300 000 0001",
      "correo": "carlos@example.com",
      "creado_por": 3,
      "creador_nombre": "Usuario de prueba"
    }
  ]
}
Campo	Significado
count	Total propio después de aplicar filtros
next	URL de la página siguiente o null
previous	URL de la página anterior o null
results	Arreglo de objetos de la página actual


La primera página se obtiene sin page o con page=1. Conservar filtros y búsqueda al cambiar de página. Para llenar selectores de propietarios y mascotas, recorrer páginas o buscar por texto; no asumir que la primera página contiene todos los registros. No agregar parámetros de tamaño de página que el backend no documente.
10. Permisos
Operación válida	Visitante	Usuario creador	Otro usuario autenticado
GET detalle	401	200	404
POST creación	401	201	201
PUT/PATCH	401	200	403
DELETE	401	204	403
POST cancelar	401	200	403
GET /api/yo/	401	200	200


Los códigos de éxito asumen que el recurso existe y se cumplen las validaciones de negocio. No existen excepciones de propiedad en la API por tener privilegios de administración de Django.

Las escrituras de detalle ignoran filtros de búsqueda para conservar 403 sobre objetos ajenos; GET/HEAD ajenos devuelven 404. OPTIONS ordinario exige token; preflight CORS no autentica ni devuelve datos. Swagger/OpenAPI permanecen públicos.

En React:
const esCreador = usuario != null && registro.creado_por === usuario.id;
const puedeCancelar = esCreador && registro.estado === 'programada';
Estas condiciones son únicamente para la presentación. El backend decide la autorización real.
11. Manejo de errores
Código	Significado	Reacción sugerida del frontend
200	Consulta, actualización o acción exitosa	Actualizar la interfaz
201	Creación exitosa	Usar el objeto devuelto
204	Eliminación exitosa	Retirar el registro, sin parsear JSON
400	Datos inválidos o regla de negocio incumplida	Mostrar errores de campos o mensaje general
401	Token ausente o inválido	Comprobar sesión; renovar token si corresponde
403	Usuario sin permiso	Informar que no puede realizar la operación
404	Recurso o página inexistente	Informar o regresar al listado
405	Método no permitido	Revisar método y ruta
500 / 503	Error interno o indisponibilidad del servicio	Mensaje general y opción de reintentar cuando proceda


Ejemplo de validación por campo (400):
{
  "fecha_hora": ["La mascota ya tiene una cita programada para esta fecha y hora."],
  "costo": ["El costo de la cita no puede ser negativo."]
}
Ejemplo de error general (400 por dependencia):
{"detail": "No se puede eliminar el propietario porque tiene mascotas asociadas."}
Ejemplo de error general (403):
{"detail": "No tienes permiso para realizar esta operación."}
Los ejemplos ilustran el formato previsto; el texto exacto puede variar. El frontend debe utilizar el código HTTP y los nombres de campos, no comparar mensajes literales. Contemplar non_field_errors para validaciones generales y respuestas que no sean JSON si ocurre un fallo de infraestructura.
12. Integración frontend y despliegue
- Utilizar un único cliente HTTP o módulo de servicios para centralizar URL base, encabezados y errores.
- Proteger rutas veterinarias; esperar Firebase restaurado y enviar Bearer en todos los GET veterinarios.
- Exigir sesión para formularios de creación y operaciones protegidas.
- Obtener /api/yo/ al iniciar la sesión y limpiar el estado de usuario al cerrarla.
- Utilizar IDs reales de la API para seleccionar propietarios y mascotas.
- Mantener el costo como decimal textual en el intercambio; formatearlo en COP para presentación.
- Mostrar errores de validación junto a los campos correspondientes.
- Configurar CORS del backend con el origen local y el de Vercel autorizado.
- Usar HTTPS para el backend en producción.
- No incluir claves de servicio de Firebase ni credenciales de PostgreSQL en el frontend.
- La API ahora aísla datos por usuario. Mantener exclusivamente registros ficticios.
12.1. Coordinación de React y despliegue

Autenticar api/client.js, useApi y cada página de useLista/traerTodo; esperar sesión Firebase, reiniciar datos/paginación al cambiar UID y descartar respuestas anteriores. useMios no necesita filtrar respuestas privadas. Conservar /api/yo/ para autoría visual (id Django, no UID); mostrar sus errores y permitir reintento. No reinsertar opciones históricas ajenas ni construir enlaces con relaciones null. No reintentar escrituras automáticamente.

Publicar primero React compatible con GET Bearer/rutas protegidas, conservando temporalmente filtros locales; después activar backend privado y verificar 401/200/400/403/404. Retirar filtros redundantes al final. El frontend existente requiere adaptación; este cambio local no implica despliegue.

13. Documentación y estado de verificación histórico (contrato original)

Implementado en `b670df4`: modelos y CRUD de propietarios, mascotas y citas; serializadores con campos explícitos y protegidos; filtros, búsqueda, ordenación y paginación de diez; historial, cancelación, permisos por creador y autenticación Firebase ID token. El costo se representa como cadena decimal con dos posiciones. No se modificó la lógica de los endpoints en esta etapa.

Verificado fuera de producción: 105/105 pruebas automatizadas aprobadas en PostgreSQL local, `manage.py check` satisfactorio, sin migraciones nuevas por generar y validación estricta del esquema OpenAPI satisfactoria. Las pruebas automatizadas simulan Firebase; la autenticación real se había comprobado localmente con dos cuentas Google. Los escaneos realizados no detectaron secretos, sin garantizar que cualquier escaneo sea exhaustivo.

Comprobaciones HTTP efectivamente realizadas en Render:

| Petición o acceso | Resultado |
| --- | --- |
| GET `/api/`, `/api/docs/`, `/api/schema/` | 200 cada uno |
| GET `/api/propietarios/`, `/api/mascotas/`, `/api/citas/` | 200 cada uno |
| GET `/api/yo/` sin token | 401 |
| GET `/api/yo/` con la primera y la segunda cuenta Google | 200 para cada cuenta |
| Formulario de Django Admin | Accesible; aún falta crear y verificar el superusuario de producción |

La colección Bruno tiene 68 peticiones y entornos Local y Produccion; se abrió correctamente, sus entornos se reconocen y se comprobó su comunicación con Render. La coma faltante entre nombres de variables secretas se corrigió manualmente en ambos entornos. Los ID tokens se gestionan como secretos locales de Bruno. Consulta [la guía de ejecución](../colecciones/README.md); no ejecutar toda la colección de una vez ni almacenar tokens en archivos versionados.

Se dispone de tres capturas de Bruno de POST sin token (401), POST con el creador (201) y PATCH ajeno (403) en Render; muestran método, URL de producción y respuesta. Esta revisión no repitió esas escrituras ni verifica por sí sola toda la secuencia de datos. Siguen pendientes la captura del PATCH propio 200, la comprobación de los cinco registros ficticios por modelo, las pruebas CRUD y acciones restantes, y la paginación local. También faltan integración con React/Vercel, CORS y autorización del dominio definitivo en Firebase.

Seguridad de despliegue: con `DEBUG=False` las cookies son Secure y HSTS se limita a una hora, sin preload ni subdominios. En Render se reconoce `X-Forwarded-Proto` y se delega la redirección HTTP a HTTPS al proxy; fuera de Render Django realiza la redirección. No exponer directamente el proceso confiando en cabeceras de clientes. Referencias: [TLS de Render](https://render.com/docs/tls), [proxy de Render](https://render.com/tutorials/web-service-vs-static-site/web-services).
