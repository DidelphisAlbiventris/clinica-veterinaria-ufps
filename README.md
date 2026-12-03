# Clínica Veterinaria

Aplicación web para la gestión de propietarios, mascotas y citas de una clínica veterinaria. El proyecto se desarrolla como parte de la asignatura **Programación Web** de la Universidad Francisco de Paula Santander (UFPS), siguiendo la variante A de la actividad de aplicación completa con inicio de sesión de Google.

El sistema integra una API REST desarrollada con Django REST Framework, una interfaz web en React y autenticación mediante Google con Firebase Authentication. El recurso principal es la cita veterinaria.

## Estado del proyecto

**Última actualización: 2 de diciembre de 2026.**

| Componente | Estado |
| --- | --- |
| Backend Django y PostgreSQL | Operativo localmente |
| Modelos, serializadores y CRUD | Implementados |
| Filtros, búsqueda, ordenación y paginación | Implementados |
| Historial de mascotas y cancelación de citas | Implementados |
| Autenticación Firebase y permisos | Implementados; validados localmente con dos cuentas reales de Google y pruebas con mocks |
| Swagger / OpenAPI 1.0.0 | Verificado localmente |
| Pruebas automatizadas del backend | 105 de 105 aprobadas (85 originales y 20 nuevas) |
| Frontend React | En desarrollo e integración pendiente de verificar |
| Auditoría de seguridad | Correcciones implementadas y verificadas localmente |
| Preparación de Render | Blueprint y script de construcción creados y validados |
| Despliegue y evidencias HTTP en producción | Pendientes |

## Enlaces de acceso

| Servicio | Desarrollo local | Producción |
| --- | --- | --- |
| Frontend | `http://localhost:5173` (previsto) | Pendiente: URL de Vercel |
| API REST | http://127.0.0.1:8000/api/ | Pendiente: URL de Render terminada en `/api/` |
| Swagger | http://127.0.0.1:8000/api/docs/ | Pendiente |
| Django Admin | http://127.0.0.1:8000/admin/ | Pendiente |

Las URLs públicas se incorporarán cuando los servicios estén desplegados y verificados.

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
| Pruebas | Django Test Framework, PostgreSQL y Bruno (cliente HTTP previsto) |
| Despliegue | Render (backend y PostgreSQL), Vercel (frontend) |
| Control de versiones | Git y GitHub |

## Arquitectura

El frontend consulta la API y obtiene la identidad del usuario mediante Firebase. Para las operaciones protegidas, envía el ID token de Firebase al backend. Django verifica el token, aplica los permisos y accede a PostgreSQL.

```mermaid
flowchart LR
    U[Usuario] --> F[React / Vite]
    F <-->|Inicio de sesión e ID token| A[Firebase Authentication]
    F <-->|HTTP / JSON| B[Django REST Framework]
    B -->|Verificación del token| A
    B <-->|ORM| D[(PostgreSQL)]
```

En producción, Vercel alojará el frontend y Render alojará la API y su base de datos.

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

## Estructura del repositorio

Monorepositorio con el backend y el frontend separados. La siguiente es la estructura objetivo de entrega; algunos archivos y carpetas de documentación, frontend y evidencias todavía están pendientes de incorporarse al repositorio.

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
├── colecciones/           # Colección HTTP de Bruno
└── evidencias/            # Capturas de pruebas contra producción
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

Las credenciales reales no deben incluirse en el README ni en Git. Para consultas públicas y pruebas simuladas no se necesitan credenciales reales de Firebase; sí son necesarias para validar tokens reales.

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

### 2. Frontend (procedimiento previsto)

Desde otra terminal, situada en la raíz del repositorio, una vez disponible el proyecto React:

```powershell
cd frontend
npm install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

No sobrescribir un `.env` existente. Configurar las variables públicas de Firebase indicadas en `frontend/.env.example` y la URL base del backend:

```dotenv
VITE_API_URL=http://127.0.0.1:8000
```

Según el contrato de API, esta variable no incluye el sufijo `/api/`; el cliente agrega la ruta correspondiente. El frontend utilizará el mismo proyecto Firebase que el backend, con el proveedor Google habilitado. Los nombres definitivos de las variables y la ejecución del frontend se verificarán durante la integración.

## API REST

Todos los endpoints REST se encuentran bajo `/api/` y las listas tienen diez registros por página.

| Método | Endpoint | Acceso |
| --- | --- | --- |
| GET | `/api/` | Público |
| GET / POST | `/api/propietarios/` | Lectura pública / creación autenticada |
| GET / PUT / PATCH / DELETE | `/api/propietarios/{id}/` | Lectura pública / cambios del creador |
| GET / POST | `/api/mascotas/` | Lectura pública / creación autenticada |
| GET / PUT / PATCH / DELETE | `/api/mascotas/{id}/` | Lectura pública / cambios del creador |
| GET | `/api/mascotas/{id}/historial/` | Público |
| GET / POST | `/api/citas/` | Lectura pública / creación autenticada |
| GET / PUT / PATCH / DELETE | `/api/citas/{id}/` | Lectura pública / cambios del creador |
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

El historial devuelve todas las citas de una mascota mediante páginas. La cancelación modifica el estado a `cancelada` y responde 400 si la cita ya está atendida o cancelada.

El contrato detallado de campos, tipos y respuestas se encuentra en [docs/API.md](docs/API.md). Los requisitos del proyecto se documentan en [docs/REQUISITOS.md](docs/REQUISITOS.md).

## Autenticación y permisos

El inicio de sesión utiliza Google mediante Firebase Authentication. La API no recibe contraseñas ni ofrece un endpoint de login propio. Las peticiones protegidas deben incluir un ID token vigente:

```http
Authorization: Bearer ID_TOKEN
```

El backend utiliza Firebase Admin SDK para verificar el token y su revocación. La identidad local se resuelve por el UID verificado, no por el correo. En la primera autenticación válida se crea el usuario de Django asociado de forma atómica. `GET /api/yo/` devuelve su identificador interno, nombre y correo.

| Operación | Sin sesión | Usuario autenticado no creador | Creador autenticado |
| --- | --- | --- | --- |
| Consultar recursos | 200 | 200 | 200 |
| Crear | 401 | 201 | 201 |
| Editar | 401 | 403 | 200 |
| Eliminar | 401 | 403 | 204 |
| Cancelar cita programada | 401 | 403 | 200 |

Los códigos corresponden a operaciones válidas sobre recursos existentes; las validaciones y dependencias pueden producir 400. Un token inválido debe producir 401. La indisponibilidad del servicio de autenticación se maneja con 503. Los permisos se comprueban en el backend, independientemente de los controles visibles en React.

Django Admin conserva su autenticación tradicional. El campo `creado_por` se asigna desde el usuario autenticado y no puede ser manipulado por el cliente. La cancelación y las actualizaciones de citas utilizan transacciones y bloqueo de filas para evitar inconsistencias concurrentes.

Por tratarse de una API académica con lecturas públicas, deben utilizarse únicamente registros ficticios. No almacenar datos personales, de contacto o clínicos reales de terceros.

## Pruebas y comprobaciones

Con el entorno virtual activo y PostgreSQL en ejecución, desde `backend/`:

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
python manage.py collectstatic --noinput
```

Resultados verificados el 2 de diciembre de 2026:

| Comprobación | Resultado |
| --- | --- |
| Suite de pruebas | 105/105 aprobadas en PostgreSQL (85 originales y 20 nuevas) |
| Comprobación de Django | Sin errores |
| Generación de migraciones | Sin cambios detectados |
| Archivos estáticos | 154 recopilados, 444 posprocesados |
| Raíz de la API y listas de recursos | HTTP 200 sin token |
| `/api/yo/` sin token | HTTP 401 con `WWW-Authenticate: Bearer` |
| Swagger | Versión 1.0.0, CRUD y acciones documentadas |

La suite incluye pruebas de modelos, serializadores, permisos, identidad, endpoints, seguridad y concurrencia. Las 20 pruebas de regresión adicionales cubren, entre otros puntos, las cookies seguras, la integridad de las relaciones y las ediciones concurrentes desde Django Admin. Las pruebas automatizadas de Firebase utilizan mocks. La autenticación real se comprobó por separado en localhost con dos cuentas de Google: GET sin token (401), GET con token válido (200), token alterado (401), POST sin token (401), POST autenticado (201), PATCH propio (200) y rechazo de modificaciones ajenas (403, según la validación manual reportada).

**Incidencia local de Windows:** durante el desarrollo, Smart App Control bloqueó la extensión nativa `_rust.pyd` de Cryptography y una biblioteca del paquete `psycopg-binary`. El bloqueo de Cryptography dejó de reproducirse y se verificó la conexión real con Firebase. Para PostgreSQL se ha utilizado la implementación Python de Psycopg con `libpq` instalada en el sistema. En una terminal nueva, únicamente si se presenta este bloqueo y PostgreSQL 19 está instalado en esa ruta, se puede configurar:

```powershell
$env:PATH = "C:\Program Files\PostgreSQL\19\bin;$env:PATH"
$env:PSYCOPG_IMPL = "python"
```

Estas variables son específicas del entorno local y no deben incorporarse a la configuración de producción. La autenticación real ya fue comprobada localmente y deberá volver a verificarse en Render. No es necesario desactivar las protecciones de Windows.

## Despliegue y seguridad

La configuración utiliza Render para Django y PostgreSQL, Vercel para React y un proyecto Firebase compartido por el grupo. Render utilizará `backend/` como directorio raíz y Vercel `frontend/`. El Blueprint `render.yaml` y el script `backend/build.sh` ya están preparados: planes gratuitos, región Virginia, Python 3.13.18, Gunicorn con un worker, conexión interna a PostgreSQL y acceso externo a la base bloqueado inicialmente. Render generará la clave privada de Django. Las credenciales de Firebase se configurarán en el Dashboard. La validación estática de estos archivos fue satisfactoria; el primer build real en Linux permanece pendiente. Consulta [docs/RENDER.md](docs/RENDER.md) para los pasos de despliegue e inicialización administrativa.

Antes de publicar y completar la entrega:

- [ ] Revisar código, archivos rastreados e historial de Git para descartar secretos.
- [x] Configurar Firebase con Google y verificar la autenticación local.
- [ ] Autorizar el dominio definitivo de Vercel en Firebase.
- [x] Preparar el Blueprint de Render y el script de construcción.
- [ ] Crear los servicios y comprobar el primer build real en Render.
- [x] Preparar la configuración de seguridad de producción y las exclusiones de Git.
- [ ] Verificar HTTPS, cookies, hosts y CORS en producción.
- [ ] Configurar las variables de entorno de producción en Render y Vercel.
- [ ] Verificar login, permisos y comunicación entre frontend y API desplegados.
- [ ] Cargar al menos cinco registros ficticios por cada modelo veterinario en producción.
- [ ] Completar la colección Bruno, las evidencias y `DECISIONES.md`.
- [ ] Incorporar las URLs públicas al README y comprobar el repositorio público.

Nunca se deben subir archivos `.env` reales, claves privadas de Firebase, tokens de sesión, contraseñas, entornos virtuales, bases de datos locales ni artefactos generados. Mantener las plantillas `.env.example` sin secretos y revisar tanto los cambios actuales como el historial del repositorio.

## Colección HTTP y evidencias

La colección de Bruno se guardará en `colecciones/`, utilizando variables para la URL base, identificadores y tokens. Los tokens reales no se incluirán en los archivos versionados.

Las evidencias obligatorias deben obtenerse contra la URL pública de Render, no contra localhost:

| Archivo | Prueba |
| --- | --- |
| `evidencias/01-sin-token-401.png` | POST sin token: HTTP 401 |
| `evidencias/02-con-token-201.png` | El mismo POST con el token de un integrante: HTTP 201 |
| `evidencias/03-otro-usuario-403.png` | PATCH o DELETE del registro anterior con el token de otro integrante: HTTP 403 |

Estas evidencias están pendientes y no deben exponer los tokens utilizados.

## Trabajo colaborativo

El flujo de trabajo acordado utiliza issues, ramas por tarea, commits pequeños desde las cuentas individuales y pull requests revisados por otro integrante antes de integrar cambios en `main`. Las instrucciones de desarrollo con agentes están en `AGENTS.md` y `.agents/skills/`. Las decisiones de seguridad y las correcciones realizadas por el equipo se documentarán en `DECISIONES.md`, con una extensión máxima de una página.

## Integrantes

Proyecto académico de Programación Web — Ingeniería de Sistemas, UFPS.

| Integrante | Código estudiantil | Responsabilidad |
| --- | --- | --- |
| Johan Alexis Barrera Vargas | 1152538 | Backend, API REST y seguridad |
| Cesar Hernan Salas Peñaranda | 1152518 | Frontend e integración |
