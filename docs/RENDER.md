# Despliegue del backend en Render

Este procedimiento prepara el backend de la clínica para un Blueprint con un servicio web y PostgreSQL gratuitos. La configuración está en [`../render.yaml`](../render.yaml); el proceso de construcción está en [`../backend/build.sh`](../backend/build.sh). Crear o aplicar el Blueprint despliega recursos externos: realizar esos pasos únicamente cuando se autorice el despliegue.

## Configuración incluida

| Elemento | Valor o procedencia |
| --- | --- |
| Servicio | Python, `free`, región `virginia`, `rootDir: backend` |
| Base de datos | PostgreSQL, `free`, región `virginia`, `ipAllowList: []` |
| Construcción | `bash build.sh`: instalar dependencias, `collectstatic`, `migrate` |
| Arranque | Gunicorn WSGI en `0.0.0.0:${PORT:-10000}`, un worker |
| Salud | `GET /api/docs/`, ruta pública sin token |
| Despliegues posteriores | Manuales (`autoDeployTrigger: off`) |

`DATABASE_URL` referencia la URL **interna** de PostgreSQL. `ipAllowList: []` impide conexiones por la URL externa, sin bloquear la comunicación interna entre el servicio y la base de datos en la misma región. El script ejecuta migraciones durante cada construcción porque `preDeployCommand` no está disponible en el plan gratuito. Antes de aplicar una migración nueva, revisar sus operaciones: una migración ejecutada durante la construcción puede persistir aunque el despliegue no termine correctamente. No hay creación automática de administradores ni carga automática de datos.

La única fijación de versión de Python para Render es `PYTHON_VERSION=3.13.18` en el Blueprint. No se usa `.python-version`; si se eligiera ese método, Render requiere el archivo en la raíz del repositorio y `PYTHON_VERSION` tendría precedencia. Python 3.13.18 es una actualización de seguridad publicada el 25 de octubre de 2026. La compatibilidad de la instalación nativa concreta se confirmará en el primer build de Render; la verificación local utiliza Python 3.13.17 y no cambia esa instalación.

## Variables del servicio

| Variable | Configuración | Acción manual |
| --- | --- | --- |
| `DATABASE_URL` | `fromDatabase`, URL interna | Ninguna; no copiar la URL externa al servicio. |
| `SECRET_KEY` | `generateValue: true` | No copiarla al repositorio. |
| `DEBUG` | `False` | Conservar en producción. |
| `PYTHON_VERSION` | `3.13.18` | Comprobar versión en el build inicial. |
| `WEB_CONCURRENCY` | `1` | Ajustar únicamente si se comprueba capacidad suficiente. |
| `ALLOWED_HOSTS` | Host exacto de `RENDER_EXTERNAL_HOSTNAME` | Si se agrega un dominio propio al backend, actualizar la configuración con ese host exacto. |
| `FIREBASE_PROJECT_ID` | `sync: false` | Introducir el ID del proyecto en el Dashboard durante la creación del Blueprint. |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | `sync: false` | Introducir el JSON privado en el Dashboard durante la creación del Blueprint, sin guardarlo en archivos versionados. |
| `CORS_ALLOWED_ORIGINS` | Vacía inicialmente | Agregar después el origen HTTPS exacto de Vercel en el Dashboard. |
| `CSRF_TRUSTED_ORIGINS` | Vacía inicialmente | Agregar únicamente orígenes HTTPS exactos si se requieren solicitudes CSRF desde otro origen. Admin usa el origen del propio backend. |

Render define automáticamente `RENDER=true` y `RENDER_EXTERNAL_HOSTNAME`; el primero activa el reconocimiento de `X-Forwarded-Proto` ya limitado a Render en Django. `PORT` puede proporcionarse en Render; Gunicorn usa 10000 si no está definida. No definir `PSYCOPG_IMPL` ni rutas de Windows en el servicio. `ALLOWED_HOSTS` contiene el host del **backend**, no el dominio de Vercel. La API usa tokens Bearer; el origen de Vercel se añade a CORS cuando se conozca, sin usar `*` ni habilitar todos los orígenes. Si más adelante cambia un valor `sync: false`, editarlo en Environment del servicio: Render solo solicita esos valores al crear inicialmente el Blueprint.

## Publicación y comprobación inicial

1. Revisar que el repositorio no incluya secretos ni archivos locales; publicar el código solo cuando se autorice. Confirmar que el nombre del servicio y el de la base de datos sean únicos. Si cambia el nombre del servicio, cambiar también `fromService.name` en el Blueprint.
2. En Render, crear una instancia de Blueprint a partir del repositorio. Verificar que ambos recursos figuren como `free` y en `virginia` antes de aplicar. Proporcionar `FIREBASE_PROJECT_ID` y `FIREBASE_SERVICE_ACCOUNT_JSON` en los campos privados solicitados. Aplicar el Blueprint inicia el primer despliegue.
3. Revisar el log de construcción: instalación de dependencias, archivos estáticos y migraciones. Confirmar la versión de Python. El arranque debe mostrar Gunicorn escuchando en el puerto asignado y el health check `/api/docs/` debe responder correctamente sin token. El acceso externo a PostgreSQL debe seguir bloqueado.
4. Comprobar por HTTPS `/api/`, `/api/docs/`, `/api/schema/` y `/admin/`. Verificar que Admin cargue sus archivos estáticos y que el inicio de sesión no presente errores de CSRF ni bucles de redirección. Comprobar `DEBUG=False`, cookies Secure y encabezado HSTS sin exponer secretos en las capturas.

## Crear el primer superusuario sin Shell de Render

El plan gratuito no ofrece Shell. Usar una estación de trabajo controlada con el entorno virtual y dependencias del backend ya instaladas. **No ejecutar `migrate`, `build.sh` ni pruebas contra la base de Render desde esta sesión.** El comando `createsuperuser` es interactivo y se ejecuta una sola vez.

1. Esperar a que termine la migración del primer despliegue. Obtener la IP pública actual de la estación de trabajo y, en la página de la base de datos de Render, sección **Info → Networking**, agregar temporalmente solo esa IP con máscara `/32` (`/128` para IPv6). No usar `0.0.0.0/0`. Confirmar que la lista contiene únicamente la dirección autorizada. Este cambio afecta solo a la conexión externa; la URL interna del servicio sigue funcionando.
2. Abrir una consola PowerShell nueva, sin transcripción ni grabación de comandos. Entrar en `backend/` y activar el entorno virtual existente. Obtener del Dashboard la URL **externa** de la base de datos. Introducirla mediante un prompt oculto, sin pegarla en el comando ni guardarla en un archivo. Debe incluir `sslmode=require`.

   ```powershell
   $env:PYTHON_DOTENV_DISABLED = "1"
   $urlSegura = Read-Host "DATABASE_URL externa de Render" -AsSecureString
   $env:DATABASE_URL = [System.Net.NetworkCredential]::new("", $urlSegura).Password
   Remove-Variable urlSegura
   if ($env:DATABASE_URL -notmatch '(^|[?&])sslmode=require(&|$)') { throw 'La URL externa debe exigir sslmode=require.' }
   $env:SECRET_KEY = [Guid]::NewGuid().ToString("N") + [Guid]::NewGuid().ToString("N")
   $env:DEBUG = "False"
   $env:ALLOWED_HOSTS = "localhost"
   python manage.py shell -c "from django.db import connection; c = connection.settings_dict; print('Host:', c['HOST'], 'Base:', c['NAME']); connection.ensure_connection()"
   ```

3. Comparar **host y nombre de base** impresos con los datos de la base de Render en el Dashboard. Si no coinciden, detenerse sin ejecutar el siguiente comando. El comando anterior solo comprueba la conexión. Luego ejecutar `python manage.py createsuperuser` y escribir nombre, correo opcional y contraseña en los prompts interactivos. No poner la contraseña en variables, argumentos, capturas ni documentación.
4. Cerrar la consola para descartar las variables temporales. En **Info → Networking**, retirar inmediatamente la IP temporal y comprobar que la lista de acceso externo vuelva a estar vacía. Verificar que `/admin/` permite iniciar sesión por HTTPS. Si se necesita repetir la operación, volver a abrir solo la IP concreta durante el tiempo indispensable.

## Cargar y verificar datos ficticios

1. Mediante Bruno, configurar la URL pública de Render como variable de entorno y los ID tokens de dos cuentas Google de prueba como variables **secretas**. No guardar tokens en archivos `.bru`, capturas ni commits.
2. Con `POST /api/propietarios/`, crear al menos cinco propietarios ficticios con documentos únicos como `DEMO-001` a `DEMO-005` y correos bajo `example.com`. Alternar las dos cuentas autenticadas para que haya distintos creadores. Guardar los IDs devueltos.
3. Con `POST /api/mascotas/`, crear al menos cinco mascotas ficticias vinculadas a los IDs anteriores. Incluir distintas especies y fechas de nacimiento no futuras. Guardar los IDs devueltos.
4. Con `POST /api/citas/`, crear al menos cinco citas para esas mascotas, con fechas y horas futuras, motivos ficticios y costos válidos. Alternar creadores. Para comprobar estados, cancelar una cita propia mediante la acción de la API y, si se necesita una cita atendida, cambiarla manualmente en Django Admin según las reglas del proyecto. No reutilizar una pareja de mascota y fecha para dos citas programadas.
5. Consultar los tres listados con el token de cada creador y comprobar sus registros, relaciones, estados y `creado_por`. Las listas están paginadas a diez registros propios; recorrer páginas si hace falta. Conservar en `colecciones/` las peticiones Bruno sin secretos y obtener las evidencias finales contra Render.

## Incorporar posteriormente Vercel

1. Obtener la URL HTTPS definitiva del frontend, con esquema y host exactos, sin barra final ni ruta; por ejemplo, `https://sitio-ejemplo.vercel.app` es solo un formato ilustrativo.
2. En **Environment** del servicio web de Render, establecer `CORS_ALLOWED_ORIGINS` a esa URL. Si también se autoriza un origen de desarrollo, incluirlo explícitamente separado por comas. Guardar y desplegar la nueva configuración; comprobar el encabezado CORS para el origen autorizado y su ausencia para otro origen.
3. Mantener `CSRF_TRUSTED_ORIGINS` vacío mientras solo Admin realice formularios con cookies en el mismo origen. Si se habilita más adelante un formulario de sesión desde un origen distinto, añadir únicamente ese origen HTTPS exacto. Configurar en Vercel la URL base pública del backend sin `/api/` final, según el contrato de la API.

## Límites y tareas pendientes

El servicio web gratuito puede suspenderse tras 15 minutos sin tráfico y tardar cerca de un minuto en reactivarse. Su sistema de archivos es efímero; los datos persistentes deben estar en PostgreSQL. La base gratuita tiene 1 GB, solo se permite una por workspace, no ofrece backups y vence a los 30 días. Después hay 14 días para actualizarla a un plan pago antes de que Render la elimine. Mantener solo datos ficticios y planificar la continuidad de los datos antes del vencimiento. El plan gratuito tampoco permite Shell ni trabajos de una sola ejecución.

La validación local del YAML, Bash, Django y OpenAPI no sustituye el primer build Linux de Render ni las pruebas HTTPS, Firebase, PostgreSQL y Bruno en la URL pública. No se ha desplegado el proyecto mediante este documento.

## Referencias oficiales

- [Blueprint y validación](https://render.com/docs/blueprint-spec)
- [Despliegue Django](https://render.com/docs/deploy-django)
- [Versión de Python en Render](https://render.com/docs/python-version)
- [Conexión y control de acceso PostgreSQL](https://render.com/docs/postgresql-creating-connecting)
- [Variables y secretos](https://render.com/docs/configure-environment-variables)
- [Variables automáticas](https://render.com/docs/environment-variables)
- [Límites del plan gratuito](https://render.com/docs/free)
- [Python 3.13.18](https://www.python.org/downloads/release/python-31318/)
