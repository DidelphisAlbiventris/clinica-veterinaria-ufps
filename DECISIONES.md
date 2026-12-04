# Decisiones del proyecto

## 1. Arquitectura e integridad

Organizamos el proyecto en un monorepositorio, separando el backend (Johan Alexis Barrera Vargas) del frontend (Cesar Hernan Salas Peñaranda). Elegimos Django REST Framework y PostgreSQL por sus mecanismos de validación, seguridad e integridad relacional. Definimos un [contrato REST](docs/API.md) para desarrollar React en paralelo y documentamos los recursos mediante Swagger/OpenAPI.

Utilizamos serializadores con campos explícitos para controlar los datos expuestos, paginación de diez registros para limitar las respuestas y costos como texto decimal para conservar su precisión. Combinamos validaciones de aplicación con restricciones de PostgreSQL y relaciones `PROTECT` para prevenir inconsistencias y eliminaciones indirectas. Separamos la edición de citas de su cancelación para controlar las transiciones de estado.

## 2. Identidad, autorización y concurrencia

Delegamos la autenticación de Google a Firebase para evitar implementar un sistema propio. Firebase Admin verifica los ID tokens y su revocación; identificamos usuarios mediante UID verificado, no por correo, y rechazamos el emulador.

El contrato original permitía lecturas públicas y creaciones autenticadas, con escrituras por creador. Tras la revisión del profesor sobre aislamiento, el equipo aprobó reemplazarlo: Firebase en lecturas/escrituras, queryset propio en lecturas, detalle ajeno 404, escritura ajena 403 y relación ajena 400. Estos detalles y el tratamiento histórico fueron aprobados por el equipo, no atribuidos individualmente al profesor. Conservamos registros/autorías; ocultamos referencias ajenas con null en ID/nombre de respuesta y exigimos repararlas al editar. Historial propio; Swagger/OpenAPI públicos. El servidor asigna `creado_por`, sin excepciones para superusuarios en la API. Django Admin conserva su autenticación tradicional.

Empleamos transacciones atómicas, bloqueos de registros y relaciones para prevenir inconsistencias concurrentes, duplicados y restauraciones accidentales de estados. Traducimos conflictos conocidos de integridad a HTTP 400 sin ocultar errores inesperados.

## 3. Seguridad y despliegue

Almacenamos credenciales locales mediante `.env` y variables de proceso; conservamos la cuenta privada de Firebase Admin fuera del repositorio y los secretos de producción en Render. La configuración pública de Firebase Web se mantiene separada. Utilizamos `.gitignore` para excluir credenciales y archivos locales.

Restringimos CORS a orígenes explícitos, desactivamos `DEBUG` en producción y protegemos las cookies. Delegamos HTTPS al proxy de Render y aplicamos HSTS de una hora, sin extenderlo a subdominios ni habilitar preload.

Elegimos Render Blueprint y PostgreSQL gestionado para reproducir la infraestructura con conexión interna y acceso externo restringido. Fijamos dependencias, utilizamos Gunicorn y WhiteNoise, y automatizamos la construcción, los archivos estáticos y las migraciones mediante `build.sh`. Garantizamos finales LF para su ejecución en Linux.

Seleccionamos el plan gratuito por el alcance académico del proyecto. Desactivamos temporalmente el despliegue automático para controlar la puesta en producción. Creamos el superusuario mediante una conexión externa temporal, restringida por IP y cifrada con TLS, sin almacenar credenciales de producción en archivos locales. Verificamos sus permisos y el acceso a Django Admin, restauramos la configuración local y retiramos la regla temporal de acceso externo.

## 4. Colaboración, pruebas y supervisión de IA

Organizamos el backend en ocho ramas con commits descriptivos y pull requests. Utilizamos worktrees para preservar el código original y verificamos su integridad mediante SHA-256: comparamos 32 archivos sin detectar diferencias funcionales.

Definimos seis skills y `AGENTS.md` para orientar al agente y mantener la planificación y revisión humana. Probamos restricciones y concurrencia con PostgreSQL real, simulando Firebase mediante mocks. La auditoría permitió ampliar la suite de 85 a 105 pruebas satisfactorias y validar estrictamente OpenAPI.

Corregimos una regeneración incorrecta de `admin.py`, un fallo de pruebas por ausencia del manifiesto de archivos estáticos y una coma omitida en los entornos Bruno. Estas correcciones evidenciaron la necesidad de revisar el código generado por IA y comprobarlo en condiciones reales.

## 5. Pruebas de integración con Bruno (contrato original)

Preparamos 68 peticiones organizadas por finalidad y dos entornos independientes. Bloqueamos las escrituras en producción por defecto y almacenamos temporalmente los ID tokens como secretos locales de Bruno, sin versionarlos.

Verificamos las operaciones CRUD, la autenticación de dos cuentas Google, la autorización por creador, las validaciones, la integridad referencial, los filtros, las búsquedas y el historial de mascotas. Conservamos cinco propietarios, cinco mascotas y cinco citas en producción, respaldando las pruebas de seguridad mediante capturas de las respuestas HTTP 401, 201 y 403. Comprobamos la paginación local con once registros temporales distribuidos en dos páginas y verificamos su posterior eliminación.

Durante las pruebas detectamos una referencia incorrecta al identificador de cita, una variable residual, una aserción incompleta, un documento desechable demasiado largo y variables temporales persistidas en los entornos. Corregimos estas inconsistencias y documentamos la configuración de la cita desechable sin modificar la lógica del backend ni debilitar sus validaciones. La experiencia confirmó la importancia de supervisar los resultados de la IA mediante revisiones y pruebas reales.

Quedan pendientes la configuración definitiva de CORS para el frontend, la activación del despliegue automático, la integración de las correcciones mediante pull request y la confirmación de la rotación de credenciales locales.