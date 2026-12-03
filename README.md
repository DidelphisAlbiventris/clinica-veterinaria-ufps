# Clínica Veterinaria

Aplicación web para la gestión de propietarios, mascotas y citas de una clínica veterinaria. El proyecto se desarrolla como parte de la asignatura **Programación Web** de la Universidad Francisco de Paula Santander (UFPS), siguiendo la variante A de la actividad de aplicación completa con inicio de sesión de Google.

El sistema integra una API REST desarrollada con Django REST Framework, una interfaz web en React y autenticación mediante Google con Firebase Authentication. El recurso principal es la cita veterinaria.

## Estado del proyecto

**Última actualización: 3 de diciembre de 2026.** Progreso estimado del backend: **93 %**; el proyecto no está terminado.

| Componente | Estado |
| --- | --- |
| Backend Django y PostgreSQL | Operativo localmente y desplegado en Render (`b670df4`) |
| Modelos, serializadores y CRUD | Implementados |
| Filtros, búsqueda, ordenación y paginación | Implementados |
| Historial de mascotas y cancelación de citas | Implementados |
| Autenticación Firebase y permisos | Implementados; dos cuentas Google verificadas localmente y en Render mediante `GET /api/yo/` |
| Swagger / OpenAPI 1.0.0 | Validación estricta satisfactoria; páginas públicas comprobadas en Render |
| Pruebas automatizadas del backend | 105 de 105 aprobadas (85 originales y 20 nuevas) |
| Frontend React | En desarrollo e integración pendiente de verificar |
| Auditoría de seguridad | Correcciones implementadas y verificadas localmente |
| Preparación de Render | Blueprint y script de construcción creados y validados |
| Backend en Render | Desplegado; endpoints públicos comprobados y `/api/yo/` sin token devuelve 401 |
| Colección Bruno y evidencias de escritura en producción | 68 peticiones y dos entornos abiertos; comunicación con Render comprobada, escrituras y capturas pendientes |

## Enlaces de acceso

| Servicio | Desarrollo local | Producción |
| --- | --- | --- |
| Frontend | `http://localhost:5173` (previsto) | Pendiente: URL de Vercel |
| API REST | http://127.0.0.1:8000/api/ | https://clinica-veterinaria-api-bn5b.onrender.com/api/ |
| Swagger | http://127.0.0.1:8000/api/docs/ | https://clinica-veterinaria-api-bn5b.onrender.com/api/docs/ |
| OpenAPI | http://127.0.0.1:8000/api/schema/ | https://clinica-veterinaria-api-bn5b.onrender.com/api/schema/ |
| Django Admin | http://127.0.0.1:8000/admin/ | https://clinica-veterinaria-api-bn5b.onrender.com/admin/ |

La raíz `/` devuelve 404 intencionalmente: la API comienza en `/api/`. La URL del frontend en Vercel sigue pendiente.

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

El frontend consulta la API y obtiene la identidad del usuario mediante Firebase. Para las operaciones protegidas, envía el ID token de Firebase al backend. Django verifica el token, aplica los permisos y accede a PostgreSQL.

```mermaid
flowchart LR
    U[Usuario] --> F[React / Vite]
    F <-->|Inicio de sesión e ID token| A[Firebase Authentication]
    F <-->|HTTP / JSON| B[Django REST Framework]
    B -->|Verificación del token| A
    B <-->|ORM| D[(PostgreSQL)]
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

## Estructura del repositorio

Monorepositorio con backend, frontend y colección Bruno separados. Las capturas de evidencia siguen pendientes.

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
│   └── clinica-veterinaria/ # 68 peticiones, entornos Local y Produccion
└── evidencias/            # Directorio previsto para capturas reales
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

Con el entorno virtual activo y PostgreSQL en ejecución, desde `backend/`. Ejecutar `collectstatic` **antes** de las pruebas que necesitan los archivos estáticos; así se resolvió el fallo inicial de la suite sin modificar la lógica del backend:

```powershell
python manage.py check
python manage.py collectstatic --noinput
python manage.py test
python manage.py makemigrations --check --dry-run
```

Resultados confirmados durante la integración y el despliegue:

| Comprobación | Resultado |
| --- | --- |
| Suite de pruebas | 105/105 aprobadas en PostgreSQL (85 originales y 20 nuevas) |
| Comprobación de Django | Sin errores |
| Generación de migraciones | Sin cambios detectados |
| Archivos estáticos | 154 recopilados, 444 posprocesados |
| Raíz de la API y listas de recursos | HTTP 200 sin token |
| `/api/yo/` sin token | HTTP 401 con `WWW-Authenticate: Bearer` |
| Swagger/OpenAPI | Versión 1.0.0, CRUD y acciones documentadas; validación estricta satisfactoria |
| Integridad de la versión integrada | 32 archivos comparados por SHA-256; siete diferencias solo CRLF/LF; ninguna diferencia funcional detectada |
| Escaneos de secretos | Ninguno detectado en los escaneos realizados; no son una garantía exhaustiva |

La suite incluye pruebas de modelos, serializadores, permisos, identidad, endpoints, seguridad y concurrencia. Las 20 pruebas de regresión adicionales cubren, entre otros puntos, las cookies seguras, la integridad de las relaciones y las ediciones concurrentes desde Django Admin. Las pruebas automatizadas de Firebase utilizan mocks. En localhost se comprobó por separado la autenticación real con dos cuentas Google y las respuestas 200, 201, 401 y 403. Esas escrituras locales no equivalen a pruebas de escritura en Render.

**Incidencia local de Windows:** durante el desarrollo, Smart App Control bloqueó la extensión nativa `_rust.pyd` de Cryptography y una biblioteca del paquete `psycopg-binary`. El bloqueo de Cryptography dejó de reproducirse y se verificó la conexión real con Firebase. Para PostgreSQL se ha utilizado la implementación Python de Psycopg con `libpq` instalada en el sistema. En una terminal nueva, únicamente si se presenta este bloqueo y PostgreSQL 19 está instalado en esa ruta, se puede configurar:

```powershell
$env:PATH = "C:\Program Files\PostgreSQL\19\bin;$env:PATH"
$env:PSYCOPG_IMPL = "python"
```

Estas variables son específicas del entorno local y no deben incorporarse a la configuración de producción. La autenticación real ya fue comprobada localmente y `GET /api/yo/` respondió 200 con cada una de dos cuentas Google en Render; las escrituras autenticadas allí siguen pendientes. No es necesario desactivar las protecciones de Windows.

## Despliegue y seguridad

La configuración utiliza Render para Django y PostgreSQL, Vercel para React y un proyecto Firebase compartido por el grupo. El [Blueprint](render.yaml) fija `rootDir: backend`, un servicio web y PostgreSQL gestionado gratuitos; la conexión de base de datos es interna y el acceso externo está restringido. El [script de construcción](backend/build.sh) instala dependencias, recopila estáticos y aplica migraciones antes de iniciar Gunicorn. `SECRET_KEY` se genera en Render y las credenciales privadas de Firebase se configuran fuera del repositorio. El despliegue automático permanece desactivado para controlar los cambios iniciales. El proxy termina HTTPS; Django limita HSTS a una hora. Consulta [docs/RENDER.md](docs/RENDER.md).

En el plan gratuito, el servicio web puede suspenderse tras 15 minutos sin tráfico y tardar aproximadamente un minuto en reactivarse; su sistema de archivos es efímero. PostgreSQL gratuito ofrece 1 GB, expira a los 30 días y no incluye respaldos automáticos. Los datos persistentes deben permanecer en PostgreSQL y se requiere planificar su continuidad antes del vencimiento. Fuente: [límites actuales de Render](https://render.com/docs/free).

En Render se comprobó `GET` 200 para `/api/`, `/api/docs/`, `/api/schema/` y las tres listas; `/api/yo/` respondió 401 sin token y 200 con cada una de dos cuentas Google. El formulario de Django Admin es accesible, pero aún falta crear y verificar el superusuario de producción. No se han ejecutado escrituras veterinarias en Render.

Antes de publicar y completar la entrega:

- [ ] Completar la auditoría final de código, archivos e historial de Git; los escaneos realizados no detectaron secretos, pero no son exhaustivos.
- [x] Configurar Firebase con Google y verificar la autenticación local.
- [x] Preparar el Blueprint de Render y el script de construcción.
- [x] Crear los servicios y comprobar el despliegue del backend en Render.
- [x] Preparar la configuración de seguridad de producción y las exclusiones de Git.
- [ ] Verificar CORS con el dominio definitivo de Vercel y autorizarlo en Firebase.
- [ ] Completar la integración frontend/API y sus comprobaciones de producción.
- [ ] Crear y verificar el superusuario de producción.
- [ ] Crear cinco propietarios, cinco mascotas y cinco citas ficticias en Render.
- [ ] Completar CRUD, acciones y evidencias Bruno 401/201/403 en Render; probar paginación temporal solo en Local.
- [ ] Publicar, revisar e integrar el pull request de Bruno; habilitar el despliegue automático cuando corresponda.
- [ ] Confirmar la rotación de credenciales locales anteriormente expuestas y comprobar el repositorio público.

Nunca se deben subir archivos `.env` reales, claves privadas de Firebase, tokens de sesión, contraseñas, entornos virtuales, bases de datos locales ni artefactos generados. Mantener las plantillas `.env.example` sin secretos y revisar tanto los cambios actuales como el historial del repositorio.

## Colección HTTP y evidencias

La [colección Bruno](colecciones/clinica-veterinaria/) contiene **68 peticiones** y dos entornos, Local y Produccion. Se abrió correctamente, los entornos se reconocen tras corregir manualmente una coma faltante entre los nombres de secretos y se verificó la comunicación con Render. Las peticiones están separadas por lecturas, autenticación, carga, escrituras, seguridad, eliminaciones y paginación local. Los valores de los ID tokens de dos cuentas Google permanecen como secretos locales de Bruno; se utilizó temporalmente una página externa al repositorio para obtenerlos.

Para ejecutarla, consultar primero [la guía de Bruno](colecciones/README.md), seleccionar el entorno y configurar los secretos localmente. **No ejecutar toda la colección con Runner.** Las escrituras en Render están bloqueadas por defecto; requieren autorización y habilitación manual temporal. Las 68 peticiones no equivalen a 68 pruebas ejecutadas: todavía no se han creado los cinco registros definitivos ni comprobado allí el CRUD veterinario.

Las evidencias obligatorias deben obtenerse contra la URL pública de Render, no contra localhost:

| Archivo | Prueba |
| --- | --- |
| `evidencias/01-sin-token-401.png` | POST sin token: HTTP 401 |
| `evidencias/02-con-token-201.png` | El mismo POST con el token de un integrante: HTTP 201 |
| `evidencias/03-otro-usuario-403.png` | PATCH o DELETE del registro anterior con el token de otro integrante: HTTP 403 |

Estas evidencias están pendientes y no deben exponer los tokens utilizados.

## Trabajo colaborativo

El backend se organizó en ocho ramas integradas en `main` mediante commits descriptivos y revisión por pull requests. Para publicar la versión integrada se utilizaron worktrees independientes y una auditoría previa de `b670df4`; se compararon 32 archivos fuente por SHA-256, con siete diferencias solo de finales de línea CRLF/LF y ninguna diferencia funcional detectada. El flujo utiliza issues y revisión de otro integrante antes de integrar cambios. Las decisiones y la supervisión del código generado por IA están en [DECISIONES.md](DECISIONES.md), limitado a una página.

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
