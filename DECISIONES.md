# Decisiones del proyecto

## 1. Arquitectura e integridad

Organizamos el proyecto en un monorepositorio, separando el backend (Johan Alexis Barrera Vargas) del frontend (Cesar Hernan Salas Peñaranda). Elegimos Django REST Framework y PostgreSQL por sus mecanismos de validación, seguridad e integridad relacional. Definimos un [contrato REST](docs/API.md) para desarrollar React en paralelo y documentamos los recursos mediante Swagger/OpenAPI.

Utilizamos serializadores con campos explícitos para controlar los datos expuestos, paginación de diez registros para limitar las respuestas y costos como texto decimal para conservar su precisión. Combinamos validaciones de aplicación con restricciones de PostgreSQL y relaciones `PROTECT` para prevenir inconsistencias y eliminaciones indirectas. Separamos la edición de citas de su cancelación para controlar las transiciones de estado.

## 2. Identidad, autorización y concurrencia

Delegamos la autenticación de Google a Firebase para evitar implementar un sistema propio. Firebase Admin verifica los ID tokens y su revocación; identificamos usuarios mediante UID verificado, no por correo, y rechazamos el emulador.

Permitimos lecturas públicas y creaciones autenticadas, restringiendo modificaciones, eliminaciones y cancelaciones al creador. El servidor asigna `creado_por`, sin excepciones para superusuarios en la API. Django Admin conserva su autenticación tradicional.

Empleamos transacciones atómicas, bloqueos de registros y relaciones para prevenir inconsistencias concurrentes, duplicados y restauraciones accidentales de estados. Traducimos conflictos conocidos de integridad a HTTP 400 sin ocultar errores inesperados.

## 3. Seguridad y despliegue

Almacenamos credenciales locales mediante `.env` y variables de proceso; conservamos la cuenta privada de Firebase Admin fuera del repositorio y los secretos de producción en Render. La configuración pública de Firebase Web se mantiene separada. Utilizamos `.gitignore` para excluir credenciales y archivos locales.

Restringimos CORS a orígenes explícitos, desactivamos `DEBUG` en producción y protegemos las cookies. Delegamos HTTPS al proxy de Render y aplicamos HSTS de una hora, sin extenderlo a subdominios ni habilitar preload.

Elegimos Render Blueprint y PostgreSQL gestionado para reproducir la infraestructura con conexión interna y acceso externo restringido. Fijamos dependencias, utilizamos Gunicorn y WhiteNoise, y automatizamos la construcción, los archivos estáticos y las migraciones mediante `build.sh`. Garantizamos finales LF para su ejecución en Linux.

Seleccionamos el plan gratuito por el alcance académico del proyecto. Desactivamos temporalmente el despliegue automático para controlar la puesta en producción.

## 4. Colaboración, pruebas y supervisión de IA

Organizamos el backend en ocho ramas con commits descriptivos y pull requests. Utilizamos worktrees para preservar el código original y verificamos su integridad mediante SHA-256: comparamos 32 archivos sin detectar diferencias funcionales.

Definimos seis skills y `AGENTS.md` para orientar al agente y mantener la planificación y revisión humana. Probamos restricciones y concurrencia con PostgreSQL real, simulando Firebase mediante mocks. La auditoría permitió ampliar la suite de 85 a 105 pruebas satisfactorias y validar estrictamente OpenAPI.

Corregimos una regeneración incorrecta de `admin.py`, un fallo de pruebas por ausencia del manifiesto de archivos estáticos y una coma omitida en los entornos Bruno. Estas correcciones evidenciaron la necesidad de revisar el código generado por IA y comprobarlo en condiciones reales.

## 5. Pruebas de integración con Bruno

Preparamos 68 peticiones organizadas por finalidad y dos entornos independientes. Bloqueamos las escrituras en producción por defecto y almacenamos temporalmente los ID tokens como secretos locales de Bruno, sin versionarlos.

Verificamos las lecturas públicas y la autenticación de dos cuentas Google en Render. Reservamos registros desechables para eliminaciones y la quinta cita para las evidencias de seguridad.

Quedan pendientes las escrituras de producción, los registros ficticios, las evidencias 401/201/403, el CORS definitivo, la activación del despliegue automático y la confirmación de la rotación de credenciales locales.