# Clínica Veterinaria

Aplicación web para la gestión de propietarios, mascotas y citas de una clínica veterinaria. El proyecto se desarrolla como parte de la asignatura **Programación Web** de la Universidad Francisco de Paula Santander (UFPS), siguiendo la variante A de la actividad de aplicación completa con inicio de sesión de Google.

El sistema integra una API REST desarrollada con Django REST Framework, una interfaz web en React y autenticación mediante Google con Firebase Authentication. El recurso principal es la cita veterinaria.

## Aislamiento por usuario: contrato 2.0.0

Tras la revisión del profesor, el equipo adoptó una política de aislamiento de información por usuario autenticado. El backend sustituye las lecturas públicas de los recursos veterinarios por consultas restringidas mediante `QuerySets` y permisos por objeto. Cada cuenta puede consultar y gestionar únicamente los registros que ha creado.

Las escrituras sobre registros ajenos conservan la respuesta 403; las lecturas de detalle ajenas devuelven 404 y las relaciones con propietarios o mascotas ajenos se rechazan con 400. Los registros históricos se conservan y las referencias a relaciones ajenas se ocultan mediante `null` en las respuestas. El contrato detallado se encuentra en [docs/API.md](docs/API.md).

La versión 2.0.0 ha sido implementada y verificada localmente en la rama `correcciones-api-profesor`. Su integración con React y su despliegue en Render están pendientes. Las evidencias y comprobaciones anteriores en producción corresponden al contrato original.

## Estado del proyecto

**Última actualización: 4 de diciembre de 2026.** Backend 2.0.0 implementado y validado localmente; integración y despliegue definitivo pendientes.

| Componente | Estado |
| --- | --- |
| Backend Django y PostgreSQL | Operativo localmente; versión anterior desplegada en Render |
| Modelos, serializadores y CRUD | Implementados; sin cambios de modelos ni nuevas migraciones |
| Filtros, búsqueda, ordenación y paginación | Implementados y restringidos por usuario |
| Historial de mascotas y cancelación de citas | Implementados; historial propio verificado localmente |
| Autenticación Firebase y permisos | Implementados; dos cuentas Google verificadas mediante `GET /api/yo/` |
| Aislamiento por usuario | Implementado y comprobado mediante pruebas automatizadas y peticiones reales en Local |
| Swagger / OpenAPI | Contrato 2.0.0 validado estrictamente sin advertencias; documentación pública |
| Pruebas automatizadas del backend | 129 de 129 aprobadas en PostgreSQL local, incluidas 23 específicas de aislamiento |
| Frontend React | Incorporado a `main` mediante el PR #11; pendiente de adaptación al contrato 2.0.0 y verificación de integración |
| Auditoría de seguridad | Revisión de las correcciones de autorización completada; rotación de credenciales locales pendiente de confirmación |
| Preparación de Render | Blueprint y script de construcción disponibles; ruta de comprobación de salud actualizada localmente |
| Backend en Render | Contrato original desplegado y verificado; actualización a 2.0.0 pendiente |
| Colección Bruno y evidencias | 84 peticiones y dos entornos; casos de aislamiento verificados manualmente en Local; tres evidencias originales de Render conservadas |

## Enlaces de acceso

| Servicio | Desarrollo local | Producción |
| --- | --- | --- |
| Frontend | `http://localhost:5173` | Pendiente: URL de Vercel |
| API REST | http://127.0.0.1:8000/api/ | https://clinica-veterinaria-api-bn5b.onrender.com/api/ |
| Swagger | http://127.0.0.1:8000/api/docs/ | https://clinica-veterinaria-api-bn5b.onrender.com/api/docs/ |
| OpenAPI | http://127.0.0.1:8000/api/schema/ | https://clinica-veterinaria-api-bn5b.onrender.com/api/schema/ |
| Django Admin | http://127.0.0.1:8000/admin/ | https://clinica-veterinaria-api-bn5b.onrender.com/admin/ |

La raíz `/` devuelve 404 intencionalmente: la API comienza en `/api/`. Con el contrato 2.0.0 local, `/api/` requiere autenticación; Swagger y OpenAPI permanecen públicos. La URL definitiva del frontend en Vercel sigue pendiente.

## Tecnologías

| Capa | Tecnología |
| --- | --- |
| Backend | Python 3.13, Django 5.2 LTS, Django REST Framework |
| Persistencia | PostgreSQL, Psycopg |
| Frontend | React, Vite y React Router |
| Autenticación | Firebase Authentication (Google), Firebase Admin SDK |
| Filtrado | django-filter |
| Documentación | drf-spectacular, Swagger UI y OpenAPI |
| Servidor de producción | Gunicorn y WhiteNoise |
| Pruebas | Django Test Framework, PostgreSQL y Bruno |
| Despliegue | Render (backend y PostgreSQL); Vercel previsto para el frontend |
| Control de versiones | Git y GitHub |

## Arquitectura

El frontend consulta la API y obtiene la identidad del usuario mediante Firebase. En el contrato 2.0.0, todas las lecturas y escrituras veterinarias requieren el ID token de Firebase. Django verifica el token, resuelve la identidad local, aplica los permisos y filtra las consultas por `creado_por` antes de recuperar los resultados de PostgreSQL. El frontend existente debe adaptarse a este contrato antes del despliegue definitivo.

```mermaid
flowchart LR
    U[Usuario] --> F[React / Vite]
    F <-->|Inicio de sesión e ID token| A[Firebase Authentication]
    F <-->|HTTP / JSON e ID token| B[Django REST Framework]
    B -->|Verificación del token| A
    B <-->|ORM y QuerySets por usuario| D[(PostgreSQL)]
```

Render aloja la API y PostgreSQL gestionado. El frontend está previsto para Vercel; su integración y URL definitiva siguen pendientes.

## Modelo de datos

| Entidad | Campos principales |
| --- | --- |
| Propietario | `nombre`, `documento` único, `telefono`, `correo` opcional |
| Mascota | `nombre`, `especie`, `raza` opcional, `fecha_nacimiento`, `propietario` |
| Cita | `mascota`, `fecha_hora`, `motivo`, `estado`, `costo` |
| IdentidadFirebase | `firebase_uid` único y referencia uno a uno al usuario de Django |

Cada propietario, mascota y cita tiene un campo `creado_por` asignado por el servidor. Las relaciones principales son un propietario a muchas mascotas y una mascota a muchas citas. Las relaciones protegidas impiden eliminar registros que tengan dependencias.

### Reglas de negocio

- La especie puede ser `perro`, `gato`, `ave` u `otro`.
- La fecha de nacimiento no puede ser futura.
- El costo de una cita no puede ser negativo; su valor inicial es cero.
- Al crear una cita, su fecha y hora deben estar en el futuro.
- Una mascota no puede tener dos citas programadas para la misma fecha y hora.
- El estado inicial es `programada`; los estados admitidos son `programada`, `atendida` y `cancelada`.
- El estado es de solo lectura en la API y la acción de cancelación solo admite citas programadas.
- Las nuevas relaciones y las actualizaciones de mascotas y citas requieren propietarios y mascotas del usuario autenticado, respectivamente. Las relaciones históricas ajenas deben repararse al editar el registro, incluso mediante `PATCH`.

## Estructura del repositorio

Monorepositorio con backend, frontend y colección Bruno separados. Se conservan las tres capturas originales de las pruebas de autorización realizadas en Render.

```text
Veterinaria/
├── .agents/skills/        # Instrucciones específicas para agentes
├── AGENTS.md              # Convenciones del proyecto
├── CLAUDE.md              # Referencia a AGENTS.md
├── DECISIONES.md          # Decisiones de seguridad del equipo
├── README.md
├── .gitignore
├── .gitattributes        # Finales de línea LF para scripts Bash
├── render.yaml            # Blueprint de Render
├── docs/
│   ├── REQUISITOS.md
│   ├── API.md
│   └── RENDER.md          # Guía de despliegue
├── backend/
│   ├── config/            # Configuración y rutas de Django
│   ├── usuarios/          # Identidad, autenticación y permisos
│   ├── veterinaria/       # Modelos, serializadores, filtros y vistas
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env.example
│   └── build.sh          # Construcción en Render
├── frontend/              # Aplicación React
├── colecciones/
│   ├── README.md          # Ejecución segura de Bruno
│   └── clinica-veterinaria/ # 84 peticiones, entornos Local y Produccion
└── evidencias/            # Tres capturas originales de autorización en Render
```

## Instalación y ejecución local

### Requisitos previos

- Python 3.13 y pip.
- PostgreSQL instalado y en ejecución.
- Node.js y npm para el frontend.
- Git.
- Acceso al proyecto Firebase del grupo para probar autenticación real.

Clonar el repositorio de GitHub del equipo y abrir su carpeta raíz en la terminal.

### 1. Backend (Windows / PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Si el entorno virtual o `.env` ya existen, no es necesario volver a crearlos ni sobrescribirlos.

Crear una base de datos PostgreSQL y un usuario con permisos sobre ella. Para las pruebas locales, el usuario debe poder crear la base de datos temporal de pruebas. El puerto de PostgreSQL debe coincidir con la instalación local (5433 en el entorno de desarrollo utilizado por el backend; puede ser 5432 en otros equipos).

Configurar `backend/.env` tomando como referencia `backend/.env.example`:

| Variable | Descripción |
| --- | --- |
| `SECRET_KEY` | Clave privada de Django |
| `DEBUG` | Modo de depuración; desactivado en producción |
| `ALLOWED_HOSTS` | Hosts autorizados |
| `DATABASE_URL` | URL de conexión PostgreSQL |
| `CORS_ALLOWED_ORIGINS` | Orígenes autorizados del frontend |
| `CSRF_TRUSTED_ORIGINS` | Orígenes de confianza para CSRF cuando corresponda |
| `FIREBASE_PROJECT_ID` | ID del proyecto Firebase del grupo |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | Credenciales privadas de Firebase Admin SDK |

Formato ilustrativo de la conexión (reemplazar los valores de ejemplo y codificar los caracteres reservados de la contraseña):

```dotenv

DATABASE_URL=postgresql://USUARIO:CONTRASENA@localhost:5433/clinica_veterinaria
```

Las credenciales reales no deben incluirse en el README ni en Git. Para Swagger/OpenAPI y pruebas simuladas no se necesitan credenciales reales de Firebase; sí son necesarias para validar tokens reales.

Aplicar migraciones e iniciar el servidor:

```powershell
python manage.py migrate
python manage.py check
python manage.py runserver
```

Para crear un usuario administrador local, si aún no existe:

```powershell
python manage.py createsuperuser
```

La API estará disponible en `http://127.0.0.1:8000/api/` y el panel de administración en `/admin/`.

### 2. Frontend

Desde otra terminal, situada en la raíz del repositorio:

```powershell
cd frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

No sobrescribir un `.env` existente. Configurar las variables públicas de Firebase indicadas en `frontend/.env.example` y la URL base del backend:

```dotenv
VITE_API_URL=http://127.0.0.1:8000
```

Según el contrato de API, esta variable no incluye el sufijo `/api/`; el cliente agrega la ruta correspondiente. El frontend utiliza el mismo proyecto Firebase que el backend, con el proveedor Google habilitado. Las variables públicas de configuración web son:

| Variable | Descripción |
| --- | --- |
| `VITE_API_URL` | URL base del backend, sin `/api/` |
| `VITE_FIREBASE_API_KEY` | Clave de configuración del SDK web |
| `VITE_FIREBASE_AUTH_DOMAIN` | Dominio de autenticación de Firebase |
| `VITE_FIREBASE_PROJECT_ID` | Identificador del proyecto Firebase |
| `VITE_FIREBASE_STORAGE_BUCKET` | Bucket del proyecto |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | Identificador del remitente |
| `VITE_FIREBASE_APP_ID` | Identificador de la aplicación web |

Las variables `VITE_*` forman parte del código distribuido al navegador y no deben contener credenciales privadas del backend. Antes del despliegue, adaptar las peticiones GET, proteger las rutas veterinarias, esperar la restauración de la sesión Firebase, limpiar datos al cambiar de cuenta y contemplar las referencias históricas nulas. Verificar después `npm run lint`, `npm run build` y el funcionamiento en navegador. La auditoría estática del frontend no sustituye estas comprobaciones.

## API REST

Todos los endpoints REST se encuentran bajo `/api/` y las listas tienen diez registros por página. La tabla describe el contrato 2.0.0 implementado localmente; el backend desplegado todavía conserva el contrato original.

| Método | Endpoint | Acceso |
| --- | --- | --- |
| GET | `/api/` | Autenticado |
| GET / POST | `/api/propietarios/` | Lectura propia / creación autenticada |
| GET / PUT / PATCH / DELETE | `/api/propietarios/{id}/` | Lectura propia / cambios del creador |
| GET / POST | `/api/mascotas/` | Lectura propia / creación autenticada |
| GET / PUT / PATCH / DELETE | `/api/mascotas/{id}/` | Lectura propia / cambios del creador |
| GET | `/api/mascotas/{id}/historial/` | Mascota y citas propias |
| GET / POST | `/api/citas/` | Lectura propia / creación autenticada |
| GET / PUT / PATCH / DELETE | `/api/citas/{id}/` | Lectura propia / cambios del creador |
| POST | `/api/citas/{id}/cancelar/` | Solo el creador |
| GET | `/api/yo/` | Usuario autenticado |
| GET | `/api/docs/` | Público |
| GET | `/api/schema/` | Público |

### Filtros y búsqueda

| Recurso | Filtros | Búsqueda (`search`) | Ordenación |
| --- | --- | --- | --- |
| Propietarios | — | Nombre y documento | ID (por defecto) |
| Mascotas | `especie` | Nombre y raza | ID (por defecto) |
| Citas | `estado`, `mascota`, `fecha_hora__date__gte`, `fecha_hora__date__lte` | Motivo y nombre de mascota | `fecha_hora`, `costo`; por defecto fecha y hora |

Ejemplo de consulta:

```http
GET /api/citas/?estado=programada&search=control&ordering=fecha_hora&page=1
Authorization: Bearer ID_TOKEN
```

Formato de una lista paginada sin registros:

```json
{
  "count": 0,
  "next": null,
  "previous": null,
  "results": []
}
```

El historial devuelve únicamente las citas propias de una mascota propia, de todos los estados y mediante páginas. El filtrado por autoría precede a las búsquedas, filtros, ordenación y paginación, por lo que `count` y `results` corresponden solo a los registros autorizados. El filtro `mascota` admite únicamente mascotas propias y devuelve 400 ante un identificador ajeno o inexistente. La cancelación modifica el estado a `cancelada` y responde 400 si la cita ya está atendida o cancelada.

El contrato detallado de campos, tipos y respuestas se encuentra en [docs/API.md](docs/API.md). Los requisitos del proyecto se documentan en [docs/REQUISITOS.md](docs/REQUISITOS.md).

## Autenticación y permisos

El inicio de sesión utiliza Google mediante Firebase Authentication. La API no recibe contraseñas ni ofrece un endpoint de login propio. Todas las peticiones a los recursos veterinarios, `/api/` y `/api/yo/` deben incluir un ID token vigente:

```http
Authorization: Bearer ID_TOKEN
```

El backend utiliza Firebase Admin SDK para verificar el token y su revocación. La identidad local se resuelve por el UID verificado, no por el correo. En la primera autenticación válida se crea el usuario de Django asociado de forma atómica. `GET /api/yo/` devuelve su identificador interno, nombre y correo.

| Operación | Sin sesión | Usuario autenticado no creador | Creador autenticado |
| --- | --- | --- | --- |
| Consultar listado | 401 | 200, solo registros propios | 200, solo registros propios |
| Consultar detalle | 401 | 404 | 200 |
| Crear | 401 | 201, con relaciones propias | 201, con relaciones propias |
| Editar | 401 | 403 | 200 |
| Eliminar | 401 | 403 | 204 |
| Cancelar cita programada | 401 | 403 | 200 |
| Consultar historial de mascota | 401 | 404 | 200, solo citas propias |

Los códigos corresponden a operaciones válidas sobre recursos existentes; las validaciones y dependencias pueden producir 400. Un token inválido debe producir 401. La indisponibilidad del servicio de autenticación se maneja con 503. Los permisos se comprueban en el backend, independientemente de los controles visibles en React.

La clase base de los ViewSets restringe las lecturas mediante `filter(creado_por=request.user)` y los permisos por objeto comprueban la autoría. Las escrituras de detalle conservan el 403 para registros ajenos; los filtros de consulta no alteran esta comprobación. Los serializadores restringen los identificadores relacionados en POST, PUT y PATCH y responden 400 ante relaciones ajenas o inexistentes. Las referencias históricas ajenas se ocultan en la salida mediante `null` en el identificador y el nombre relacionado; no se reasignan ni eliminan datos automáticamente. Swagger y OpenAPI siguen siendo públicos. Un preflight CORS no concede acceso a los datos.

Django Admin conserva su autenticación tradicional y acceso administrativo global conforme a sus permisos. La API REST no concede excepciones automáticas a superusuarios. El campo `creado_por` se asigna desde el usuario autenticado y no puede ser manipulado por el cliente. La cancelación y las actualizaciones de citas utilizan transacciones y bloqueo de filas para evitar inconsistencias concurrentes.

Por tratarse de una API académica, incluso tras el aislamiento, deben utilizarse únicamente registros ficticios. No almacenar datos personales, de contacto o clínicos reales de terceros.

## Pruebas y comprobaciones

Con el entorno virtual activo y PostgreSQL en ejecución, desde `backend/`. Ejecutar `collectstatic` **antes** de las pruebas que necesitan los archivos estáticos:

```powershell
python manage.py check
python manage.py collectstatic --noinput
python manage.py test
python manage.py makemigrations --check --dry-run
python manage.py spectacular --validate --fail-on-warn
```

La suite utiliza una base de datos de pruebas independiente. Verificar siempre que la configuración corresponde a PostgreSQL local antes de ejecutarla; no utilizar la base de producción.

### Validación local del contrato 2.0.0

Resultados de las comprobaciones realizadas el 4 de diciembre de 2026:

| Comprobación | Resultado |
| --- | --- |
| Suite completa del backend | 129/129 aprobadas en PostgreSQL 19.0 |
| Pruebas específicas de aislamiento | 23/23 aprobadas, incluidas en las 129 de la suite completa |
| Concurrencia e integridad referencial | Pruebas aprobadas |
| Comprobación de Django | Sin errores |
| Generación de migraciones | Sin cambios detectados |
| Swagger/OpenAPI | Versión 2.0.0; validación estricta sin advertencias |
| Relaciones históricas cruzadas | Ninguna detectada en la base local durante el diagnóstico |
| Revisión de código y secretos | Revisión del diff realizada; los patrones examinados no detectaron secretos reales en los cambios revisados. El escaneo no es exhaustivo |

Las pruebas automatizadas cubren modelos, serializadores, permisos, identidad, endpoints, seguridad, concurrencia y aislamiento. Las comprobaciones de Firebase mediante mocks y la autenticación simulada de pruebas se complementaron con pruebas manuales de autenticación real en Bruno.

### Pruebas manuales de integración en Local

Se utilizó el servidor Django local, conectado a PostgreSQL, y dos cuentas de Google independientes. Se verificaron los siguientes casos:

| Comprobación | Resultado |
| --- | --- |
| `GET /api/yo/` con cada cuenta | HTTP 200; identidades Django diferentes |
| Raíz y listados veterinarios sin token | HTTP 401 con `WWW-Authenticate: Bearer` |
| Swagger sin token | HTTP 200 |
| Listados de propietarios, mascotas y citas | HTTP 200; únicamente registros propios |
| Conteos de paginación | Correspondientes a los registros del usuario autenticado |
| Detalles e historial de registros ajenos | HTTP 404 |
| Creación y actualización con relaciones ajenas | HTTP 400 |
| Escritura ajena con filtros de consulta manipulados | HTTP 403 |
| Historial de mascotas propias | HTTP 200; únicamente citas autorizadas |
| Búsquedas, filtros y ordenación | Comprobados manualmente |
| Integridad de las citas consultadas tras las operaciones rechazadas | Fechas, motivos, costos, estados y autorías conservados |

Las consultas de ambos usuarios permitieron comprobar el aislamiento con registros coexistentes en la misma base de datos:

| Recurso | Usuario A | Usuario B | Total de registros consultados |
| --- | ---: | ---: | ---: |
| Propietarios | 1 | 4 | 5 |
| Mascotas | 1 | 2 | 3 |
| Citas | 1 | 3 | 4 |

Se ejecutaron los casos relevantes de Bruno, no la colección completa de 84 peticiones. Los resultados del contrato 2.0.0 corresponden exclusivamente al entorno local. No se añadieron nuevas capturas al repositorio; las tres evidencias originales se conservan.

### Comprobaciones históricas del contrato 1.0.0

| Comprobación | Resultado histórico |
| --- | --- |
| Suite de pruebas | 105/105 aprobadas en PostgreSQL (85 originales y 20 nuevas) |
| Comprobación de Django y migraciones | Sin errores ni cambios detectados |
| Archivos estáticos | 154 recopilados, 444 posprocesados |
| Raíz de la API y listas de recursos | HTTP 200 sin token según el contrato anterior |
| `/api/yo/` sin token | HTTP 401 con `WWW-Authenticate: Bearer` |
| Swagger/OpenAPI | Versión 1.0.0, validación estricta satisfactoria |
| Integridad de la versión integrada | 32 archivos comparados por SHA-256; siete diferencias solo CRLF/LF; ninguna diferencia funcional detectada |

Los resultados históricos documentan la versión anterior y no acreditan el despliegue de la nueva política de aislamiento.

**Incidencia local de Windows:** durante el desarrollo, Smart App Control bloqueó la extensión nativa `_rust.pyd` de Cryptography y una biblioteca del paquete `psycopg-binary`. El bloqueo de Cryptography dejó de reproducirse y se verificó la conexión real con Firebase. Para PostgreSQL se ha utilizado la implementación Python de Psycopg con `libpq` instalada en el sistema. En una terminal nueva, únicamente si se presenta este bloqueo y PostgreSQL 19 está instalado en esa ruta, se puede configurar:

```powershell
$env:PATH = "C:\Program Files\PostgreSQL\19\bin;$env:PATH"
$env:PSYCOPG_IMPL = "python"
```

Estas variables son específicas del entorno local y no deben incorporarse a la configuración de producción. No es necesario desactivar las protecciones de Windows.

## Despliegue y seguridad

La configuración utiliza Render para Django y PostgreSQL, Vercel para React y un proyecto Firebase compartido por el grupo. El [Blueprint](render.yaml) fija `rootDir: backend`, un servicio web y PostgreSQL gestionado. El [script de construcción](backend/build.sh) instala dependencias, recopila estáticos y aplica migraciones antes de iniciar Gunicorn. `SECRET_KEY` se genera en Render y las credenciales privadas de Firebase se configuran fuera del repositorio. El despliegue automático permanece desactivado para coordinar la integración de React con el contrato 2.0.0. El proxy termina HTTPS; Django limita HSTS a una hora. Consulta [docs/RENDER.md](docs/RENDER.md).

Los servicios gratuitos tienen límites de disponibilidad, almacenamiento y retención. Los datos persistentes deben permanecer en PostgreSQL y se requiere planificar su continuidad antes del vencimiento del servicio. Fuente: [límites de Render](https://render.com/docs/free).

En Render se verificó el contrato original: la raíz, los listados y la documentación respondían 200 sin token; `/api/yo/` respondió 401 sin token y 200 con cada una de dos cuentas Google. Se creó y verificó el superusuario de producción, se cargaron cinco propietarios, cinco mascotas y cinco citas ficticias y se obtuvieron las tres evidencias obligatorias de escritura. Estas comprobaciones son anteriores al contrato 2.0.0.

En el contrato nuevo, `/api/` requiere autenticación. El Blueprint se ha actualizado localmente con `healthCheckPath: /api/docs/`, una ruta pública que permite comprobar que Django responde. Antes de desplegar, verificar la configuración efectiva del servicio en Render; esta ruta no sustituye una comprobación específica de PostgreSQL.

Se verificó CORS en Render para el origen local `http://localhost:5173`. El dominio `localhost` está autorizado en Firebase. El dominio definitivo de Vercel aún debe confirmarse y configurarse en ambos servicios.

Antes de completar la entrega:

- [x] Configurar Firebase con Google y verificar la autenticación real local y en Render.
- [x] Preparar el Blueprint de Render y el script de construcción.
- [x] Crear los servicios y comprobar el despliegue inicial del backend en Render.
- [x] Preparar la configuración de seguridad de producción y las exclusiones de Git.
- [x] Crear y verificar el superusuario de producción.
- [x] Crear cinco propietarios, cinco mascotas y cinco citas ficticias en Render.
- [x] Obtener las evidencias originales de autorización 401/201/403 en Render y verificar paginación temporal en Local.
- [x] Incorporar el frontend a `main` y realizar su auditoría estática.
- [x] Implementar y validar localmente el aislamiento por usuario del contrato 2.0.0.
- [x] Adaptar las colecciones Bruno y comprobar manualmente los casos relevantes de aislamiento en Local.
- [x] Actualizar localmente la ruta de comprobación de salud del Blueprint.
- [ ] Revisar e integrar el pull request de las correcciones del backend.
- [ ] Adaptar React a las lecturas autenticadas, las relaciones históricas nulas y el cambio de cuenta.
- [ ] Ejecutar lint, compilación y pruebas de integración en navegador con dos cuentas.
- [ ] Configurar Vercel y autorizar su dominio definitivo en Firebase y CORS de Render.
- [ ] Comprobar la ruta de salud efectiva de Render y coordinar el despliegue del frontend y el backend 2.0.0.
- [ ] Verificar el aislamiento y las funcionalidades principales en producción; habilitar el despliegue automático cuando corresponda.
- [ ] Confirmar la rotación de las credenciales locales anteriormente expuestas y completar la revisión de secretos del repositorio público.

Nunca se deben subir archivos `.env` reales, claves privadas de Firebase, tokens de sesión, contraseñas, entornos virtuales, bases de datos locales ni artefactos generados. Mantener las plantillas `.env.example` sin secretos y revisar tanto los cambios actuales como el historial del repositorio. Los escaneos previos identificaron una clave Django histórica que no debe utilizarse; las rotaciones pendientes requieren confirmación. No se publican valores de credenciales en la documentación.

## Colección HTTP y evidencias

La [colección Bruno](colecciones/clinica-veterinaria/) contiene **84 peticiones** y dos entornos, Local y Produccion (68 del contrato original y 16 nuevas de aislamiento). Las lecturas de recursos veterinarios incluyen el token correspondiente al usuario y las pruebas específicas de acceso anónimo y documentación pública permanecen sin autenticación. Los valores de los ID tokens de las dos cuentas Google se gestionan como secretos locales de Bruno.

Para ejecutarla, consultar primero [la guía de Bruno](colecciones/README.md), seleccionar el entorno y configurar los secretos, identificadores y fechas localmente. **No ejecutar toda la colección con Runner.** Las escrituras en Render están bloqueadas por defecto; requieren autorización y habilitación manual temporal. Las nuevas pruebas negativas de escritura se restringen a Local. El número de peticiones disponibles no equivale al número de pruebas ejecutadas.

Los casos de aislamiento se comprobaron manualmente en Local. Las nuevas peticiones no se han ejecutado contra Render y no certifican el contrato privado en producción.

Se conservan únicamente las tres evidencias originales obtenidas contra la URL pública de Render:

| Archivo | Prueba |
| --- | --- |
| `evidencias/01-sin-token-401.png` | POST sin token: HTTP 401 |
| `evidencias/02-con-token-201.png` | El mismo POST con el token de un integrante: HTTP 201 |
| `evidencias/03-otro-usuario-403.png` | PATCH del registro anterior con el token de otro integrante: HTTP 403 |

Estas capturas corresponden al contrato original. No se incorporaron nuevas evidencias gráficas para las correcciones 2.0.0; sus resultados locales se documentan en la sección de pruebas y comprobaciones. Las evidencias no deben exponer los tokens utilizados.

## Trabajo colaborativo

El backend se organizó en ocho ramas integradas en `main` mediante commits descriptivos y revisión por pull requests. Para publicar la versión integrada se utilizaron worktrees independientes y una auditoría previa de `b670df4`; se compararon 32 archivos fuente por SHA-256, con siete diferencias solo de finales de línea CRLF/LF y ninguna diferencia funcional detectada. El flujo utiliza issues y revisión de otro integrante antes de integrar cambios. El frontend se integró en `main` mediante el PR #11 (`c8cb2b3`). Las correcciones posteriores a la revisión del profesor se realizaron en `correcciones-api-profesor`, partiendo de esa versión integrada; su publicación y revisión mediante pull request están pendientes. Las decisiones y la supervisión del código generado por IA están en [DECISIONES.md](DECISIONES.md), limitado a una página.

### Skills especializadas

| Skill | Responsabilidad |
| --- | --- |
| [drf-endpoint](.agents/skills/drf-endpoint/SKILL.md) | Modelos, serializadores, vistas y contrato REST |
| [firebase-security](.agents/skills/firebase-security/SKILL.md) | Tokens Firebase, identidad y propiedad |
| [backend-testing](.agents/skills/backend-testing/SKILL.md) | Pruebas automatizadas de dominio y API |
| [code-review](.agents/skills/code-review/SKILL.md) | Revisión de cambios, seguridad y regresiones |
| [render-deployment](.agents/skills/render-deployment/SKILL.md) | Despliegue y configuración de producción |
| [bruno-testing](.agents/skills/bruno-testing/SKILL.md) | Peticiones HTTP y evidencias |

## Integrantes

Proyecto académico de Programación Web — Ingeniería de Sistemas, UFPS.

| Integrante | Código estudiantil | Responsabilidad |
| --- | --- | --- |
| Johan Alexis Barrera Vargas | 1152538 | Backend, API REST y seguridad |
| Cesar Hernan Salas Peñaranda | 1152518 | Frontend e integración |
