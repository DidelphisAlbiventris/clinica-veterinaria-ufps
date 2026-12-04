# Requisitos — Clínica veterinaria

## Cambio de contrato: aislamiento por usuario

La revisión del profesor motivó adoptar aislamiento. Posteriormente, el equipo aprobó la matriz concreta: Firebase en todos los recursos veterinarios y /api/, lecturas propias y detalle ajeno 404, escrituras ajenas 403 y relaciones ajenas 400. Esta decisión sustituye las lecturas públicas y relaciones entre creadores distintos del contrato original. No se atribuyen al profesor esos detalles técnicos. Las evidencias anteriores conservan validez histórica, no certifican el contrato nuevo. Swagger/OpenAPI y Django Admin mantienen accesos independientes.

## 1. Descripción del proyecto

Sistema de gestión de propietarios, mascotas y citas veterinarias mediante una API REST desarrollada con Django REST Framework y PostgreSQL.

La autenticación se realiza mediante Google utilizando Firebase Authentication.

El recurso principal del sistema es Cita.

### 1.1. Tecnologías

| Tecnología | Responsabilidad |
|---|---|
| Python 3.13 | Lenguaje del backend |
| Django 5.2 LTS | Framework principal |
| Django REST Framework | API REST |
| PostgreSQL | Persistencia de datos |
| Firebase Authentication | Autenticación mediante Google |
| Firebase Admin SDK | Verificación de identidad |
| django-filter | Filtrado de recursos |
| drf-spectacular | Swagger y OpenAPI |
| Bruno | Pruebas HTTP y evidencias |
| Render | Despliegue del backend |
| React y Vite | Frontend |
| Vercel | Despliegue del frontend |
| Git y GitHub | Control de versiones |

### 1.2. Aplicaciones del backend

- `config`: configuración general del proyecto.
- `usuarios`: identidad Firebase, autenticación y permisos.
- `veterinaria`: modelos, serializadores, filtros, ViewSets y reglas de negocio.

### 1.3. Alcance

El backend debe permitir registrar, consultar, modificar y eliminar propietarios, mascotas y citas; consultar el historial de citas de una mascota; cancelar citas programadas; identificar usuarios mediante Firebase y controlar las operaciones según la autoría de los registros.

No implementar funcionalidades adicionales como facturación, inventario, asignación de veterinarios o sistemas de roles personalizados.

## 2. Convenciones generales

### 2.1. Modelos

- Nombres de entidades en español y PascalCase; nombres de campos en español y snake_case.
- Conservar los nombres originales de los campos del usuario estándar de Django.
- Utilizar `BigAutoField` como clave primaria de los nuevos modelos. No modificar la clave primaria del usuario estándar.
- Utilizar `ForeignKey` para relaciones muchos a uno y `OneToOneField` para relaciones uno a uno.
- Utilizar `TextChoices` para campos con valores predefinidos.
- Utilizar `settings.AUTH_USER_MODEL` para referenciar usuarios.
- Los campos obligatorios no admiten valores nulos ni vacíos.
- Los campos de texto opcionales admiten cadenas vacías, no NULL.
- Eliminar espacios al principio y al final de campos de texto del dominio y rechazar cadenas compuestas únicamente por espacios en campos obligatorios. No normalizar el UID de Firebase.

### 2.2. Fechas y horas

- `LANGUAGE_CODE = "es"`.
- `TIME_ZONE = "America/Bogota"`.
- `USE_TZ = True`.
- Utilizar `timezone.now()` para comparar fecha y hora y `timezone.localdate()` para comparar fechas locales.
- Utilizar ISO 8601 para intercambiar fechas y horas mediante la API.
- Mantener coherencia entre la zona horaria de las validaciones y la de los filtros.

### 2.3. Base de datos

PostgreSQL es obligatorio en desarrollo y producción.

- Utilizar `DATABASE_URL` para configurar la conexión.
- No utilizar SQLite como alternativa automática.
- Implementar restricciones de integridad cuando corresponda.
- Gestionar las tablas mediante migraciones de Django, no crearlas manualmente.
- Versionar las migraciones en GitHub.

Las longitudes, precisiones, nombres de campos derivados y estrategias de integridad establecidas aquí son decisiones técnicas del proyecto que complementan los requisitos de la actividad académica.

## 3. Identidad de usuarios

### 3.1. Estrategia de identidad

Se conserva el modelo de usuario predeterminado de Django (`auth.User`). Las migraciones iniciales ya fueron aplicadas en PostgreSQL.

- No implementar `AbstractUser` ni crear un modelo de usuario personalizado.
- No agregar ni modificar `AUTH_USER_MODEL` en `settings.py`; conservar su valor predeterminado `auth.User`.
- No modificar las migraciones iniciales de Django ni reinicializar la base de datos para incorporar Firebase.
- Asociar la identidad externa mediante una entidad independiente llamada `IdentidadFirebase`, perteneciente a la aplicación `usuarios`.

### 3.2. Usuario estándar de Django

Representa al usuario interno independientemente del método de autenticación. Se utiliza para identificar usuarios autenticados, establecer la autoría, comprobar permisos y administrar el sistema.

| Campo | Tipo Django | Longitud | Obligatorio | Único |
|---|---|---:|---|---|
| id | AutoField | N/A | Automático | Sí |
| username | CharField | 150 | Sí | Sí |
| first_name | CharField | 150 | No | No |
| last_name | CharField | 150 | No | No |
| email | EmailField | 254 | No en Django | No |
| password | CharField | 128 | Gestionado por Django | No |
| is_active | BooleanField | N/A | Sí | No |
| is_staff | BooleanField | N/A | Sí | No |
| is_superuser | BooleanField | N/A | Sí | No |
| date_joined | DateTimeField | N/A | Automático | No |
| last_login | DateTimeField | N/A | No | No |

Estos campos pertenecen a Django y no se deben redefinir.

#### Usuarios autenticados mediante Firebase

- Generar un `username` interno, único y opaco, compatible con Django. Manejar colisiones sin vincular usuarios distintos.
- No utilizar el correo ni el nombre visible como identificador único.
- Obtener el nombre y el correo exclusivamente de datos de identidad verificados; respetar las longitudes de Django.
- Establecer una contraseña inutilizable con `set_unusable_password()`.
- Crear con `is_active=True`, `is_staff=False`, `is_superuser=False` y sin permisos administrativos.
- No almacenar contraseñas de Google ni tokens Firebase.
- No alterar contraseñas, privilegios o estado administrativo de usuarios existentes; no reactivar cuentas inactivas automáticamente.

#### Usuarios administrativos locales

Los usuarios creados mediante `createsuperuser` utilizan la autenticación tradicional de Django, pueden existir sin identidad Firebase y conservan sus permisos administrativos. No necesitan iniciar sesión con Google.

### 3.3. IdentidadFirebase

Entidad auxiliar que representa la asociación persistente entre una identidad externa verificada por Firebase y un usuario interno de Django. No representa una sesión ni almacena credenciales.

| Campo | Tipo Django | Longitud | Obligatorio | Único | Predeterminado |
|---|---|---:|---|---|---|
| id | BigAutoField | N/A | Automático | Sí | Autogenerado |
| usuario | OneToOneField | N/A | Sí | Sí | Ninguno |
| firebase_uid | CharField | 128 | Sí | Sí | Ninguno |

**id**

- Clave primaria autogenerada; entero positivo.
- Identificador interno de la asociación, no utilizado para autenticar usuarios ni expuesto en la API pública.

**usuario**

- `OneToOneField(settings.AUTH_USER_MODEL, on_delete=CASCADE, related_name="identidad_firebase")`.
- Columna PostgreSQL: `usuario_id`.
- `null=False`, `blank=False`; relación única y obligatoria.
- Cada identidad pertenece a exactamente un usuario; cada usuario puede tener cero o una identidad.
- Si se elimina legítimamente el usuario, se elimina su asociación auxiliar.

**firebase_uid**

- `CharField(max_length=128, unique=True, null=False, blank=False)`; sin valor predeterminado.
- Sensible a mayúsculas y minúsculas. No modificar ni normalizar el UID recibido.
- Almacenar exclusivamente el UID del token Firebase verificado, nunca valores procedentes del cuerpo de una petición.
- Mantener la restricción de base de datos que impide almacenar una cadena vacía (`identidad_firebase_uid_no_vacio`).

No almacena correo electrónico, contraseña, ID token, refresh token, credenciales de Google ni claves privadas.

#### Restricciones de identidad

- Un UID solo puede estar asociado a un usuario y un usuario solo puede estar asociado a un UID.
- No vincular cuentas automáticamente por coincidencias de correo o nombre, incluidos superusuarios.
- No permitir modificar arbitrariamente asociaciones existentes.
- No exponer endpoints CRUD de IdentidadFirebase ni su UID en respuestas públicas.
- Los administradores locales no requieren una IdentidadFirebase.

### 3.4. Creación y recuperación del usuario

1. Verificar correctamente el token y obtener el UID verificado.
2. Buscar una IdentidadFirebase con ese UID.
3. Si existe, recuperar el usuario Django asociado y rechazar la autenticación si está inactivo.
4. Si no existe, crear un usuario Django sin privilegios administrativos y con contraseña inutilizable.
5. Crear la correspondiente IdentidadFirebase y devolver el usuario como usuario autenticado.

La creación del usuario y su IdentidadFirebase debe realizarse dentro de una transacción atómica. Si dos peticiones simultáneas corresponden al mismo UID, únicamente debe persistir una asociación válida y su usuario correspondiente. Manejar conflictos de unicidad sin dejar usuarios huérfanos; utilizar reintentos limitados para colisiones del username.

Los cambios de nombre y correo pueden sincronizarse desde datos verificados, sin modificar el UID ni los privilegios.

## 4. Campo común: creado_por

### 4.1. Significado

Identifica al usuario Django que creó un registro de Propietario, Mascota o Cita. No representa necesariamente al propietario de una mascota: el dueño se identifica mediante `propietario` y el autor del registro mediante `creado_por`.

### 4.2. Especificaciones

| Propiedad | Valor |
|---|---|
| Nombre | creado_por |
| Tipo Django | ForeignKey |
| Modelo relacionado | settings.AUTH_USER_MODEL |
| Modelo efectivo | auth.User |
| Valor almacenado | Clave primaria del usuario Django |
| Columna PostgreSQL | creado_por_id |
| Obligatorio | Sí |
| Único | No |
| null | False |
| blank | False |
| on_delete | PROTECT |
| Valor predeterminado | Ninguno |
| Escritura desde API | No permitida |
| Lectura desde API | Permitida |

### 4.3. Relaciones inversas

| Modelo | related_name |
|---|---|
| Propietario | propietarios_creados |
| Mascota | mascotas_creadas |
| Cita | citas_creadas |

Un usuario puede crear múltiples registros de cada modelo. Cada registro tiene exactamente un creador.

### 4.4. Reglas de seguridad

- Obtener el valor exclusivamente de `request.user` durante la creación mediante la API; debe corresponder al usuario autenticado por Firebase.
- Asignarlo mediante `perform_create()` en los ViewSets.
- No permitir establecerlo o modificarlo desde el cliente.
- No almacenar directamente token, UID ni correo en este campo.
- Declararlo de solo lectura en los serializadores.
- PUT y PATCH deben conservar el creador original.
- Solo el creador puede modificar, eliminar o ejecutar acciones POST sobre su registro mediante la API.
- En Django Admin, asignar automáticamente el administrador autenticado al crear y conservar el creador original al editar.

### 4.5. Representación en API

- `creado_por`: identificador interno numérico del usuario Django.
- `creador_nombre`: nombre visible obtenido mediante `source`, de solo lectura. Si no hay nombre disponible, utilizar «Usuario».
- No exponer correo, UID, contraseña, username interno ni privilegios del creador en respuestas públicas.

## 5. Modelos del dominio

### 5.1. Propietario

Representa a la persona responsable de una o varias mascotas de la clínica. No debe confundirse con el usuario autenticado; puede existir sin cuenta Google o usuario Django.

| Campo | Tipo Django | Longitud | Obligatorio | Único | Predeterminado |
|---|---|---:|---|---|---|
| id | BigAutoField | N/A | Automático | Sí | Autogenerado |
| nombre | CharField | 150 | Sí | No | Ninguno |
| documento | CharField | 30 | Sí | Sí | Ninguno |
| telefono | CharField | 20 | Sí | No | Ninguno |
| correo | EmailField | 254 | No | No | Cadena vacía |
| creado_por | ForeignKey | N/A | Automático en API | No | Ninguno |

#### id

Clave primaria autogenerada, entero positivo, inmutable y de solo lectura en API.

#### nombre

- Nombre completo, `CharField(max_length=150, null=False, blank=False)`.
- Admite Unicode, espacios, tildes y nombres compuestos.
- No es único. No admite valores vacíos ni cadenas de espacios.
- No imponer restricciones arbitrarias a la composición del nombre.
- Ejemplo ficticio: `Carlos Martínez`.

#### documento

- Identificador del documento, `CharField(max_length=30, unique=True, null=False, blank=False)`.
- Se almacena como texto para preservar ceros iniciales y admitir identificadores alfanuméricos.
- Eliminar espacios en los extremos; no convertir a tipo numérico.
- Unicidad global garantizada en la base de datos y mediante el serializador.
- Ejemplo ficticio: `DOC-000001`.

#### telefono

- `CharField(max_length=20, null=False, blank=False)`; no es único.
- Almacenar como texto y aceptar solo dígitos ASCII (`0` a `9`), con un único signo `+` opcional exclusivamente al inicio (`^\+?[0-9]+$`).
- Rechazar espacios, letras, signos adicionales, números negativos y valores vacíos.
- No imponer una longitud fija de diez dígitos.
- Ejemplo ficticio: `+573000000001`.

#### correo

- `EmailField(max_length=254, null=False, blank=True, default="")`.
- Opcional, no único, formato válido cuando se proporciona.
- Si se omite, almacenar una cadena vacía.
- No utilizar este correo para autenticación ni para vincular cuentas Firebase.
- Ejemplo: `propietario@example.com`.

#### creado_por

Referencia al usuario Django que registró al propietario, conforme al apartado 4.

#### Reglas de negocio

- Un propietario puede tener cero o múltiples mascotas.
- No necesita ser un usuario autenticado.
- Distintos propietarios pueden compartir nombre, teléfono o correo, pero no documento.
- No eliminar un propietario mientras tenga mascotas relacionadas.

### 5.2. Mascota

Representa a un animal registrado en la clínica y asociado a un propietario existente.

| Campo | Tipo Django | Longitud | Obligatorio | Único | Predeterminado |
|---|---|---:|---|---|---|
| id | BigAutoField | N/A | Automático | Sí | Autogenerado |
| nombre | CharField | 100 | Sí | No | Ninguno |
| especie | CharField | 10 | Sí | No | Ninguno |
| raza | CharField | 100 | No | No | Cadena vacía |
| fecha_nacimiento | DateField | N/A | Sí | No | Ninguno |
| propietario | ForeignKey | N/A | Sí | No | Ninguno |
| creado_por | ForeignKey | N/A | Automático en API | No | Ninguno |

#### id

Clave primaria autogenerada, entero positivo, de solo lectura en API.

#### nombre

- `CharField(max_length=100, null=False, blank=False)`.
- Admite Unicode, espacios y nombres compuestos; no es único ni admite cadenas vacías.
- Ejemplo: `Max`.

#### especie

- `CharField(max_length=10, null=False, blank=False)`; sin valor predeterminado.
- Implementar mediante `TextChoices`.

| Valor almacenado | Etiqueta visible |
|---|---|
| perro | Perro |
| gato | Gato |
| ave | Ave |
| otro | Otro |

La API recibe y devuelve los valores almacenados, no las etiquetas. Rechazar cualquier valor no permitido.

#### raza

- `CharField(max_length=100, null=False, blank=True, default="")`.
- Opcional y no única; no depende de un catálogo adicional.
- Si no se conoce, almacenar una cadena vacía.
- Ejemplo: `Labrador`.

#### fecha_nacimiento

- `DateField(null=False, blank=False)`; sin valor predeterminado; no única.
- Formato de entrada y salida: `YYYY-MM-DD`.
- Debe ser una fecha válida, no posterior a `timezone.localdate()`; puede coincidir con la fecha actual.
- No requiere hora. No imponer límites de antigüedad no solicitados.
- Ejemplo: `2022-05-18`.

#### propietario

- `ForeignKey(Propietario, on_delete=PROTECT, related_name="mascotas")`.
- Columna PostgreSQL: `propietario_id`; almacena su clave primaria.
- `null=False`, `blank=False`; obligatorio, no único, debe referenciar un propietario existente.
- La API recibe un ID entero, no un objeto anidado.
- Puede modificarse por el creador de la mascota mediante PUT o PATCH si el nuevo propietario existe y fue creado por el usuario autenticado.

#### creado_por

Referencia al usuario Django que registró la mascota, conforme al apartado 4.

#### Reglas de negocio

- Cada mascota pertenece a exactamente un propietario; un propietario puede tener múltiples mascotas.
- Varias mascotas pueden tener el mismo nombre.
- La especie debe ser válida, la raza puede omitirse y la fecha de nacimiento no puede ser futura.
- No eliminar mascotas que tengan citas relacionadas.
- Exigir en la API un propietario del usuario autenticado, incluso si PATCH omite una relación histórica ajena.

### 5.3. Cita

Representa una consulta o atención veterinaria asociada a una mascota. Es el recurso principal de la aplicación.

| Campo | Tipo Django | Longitud o precisión | Obligatorio | Único | Predeterminado |
|---|---|---|---|---|---|
| id | BigAutoField | N/A | Automático | Sí | Autogenerado |
| mascota | ForeignKey | N/A | Sí | No | Ninguno |
| fecha_hora | DateTimeField | N/A | Sí | No individualmente | Ninguno |
| motivo | TextField | 500 caracteres | Sí | No | Ninguno |
| estado | CharField | 10 caracteres | Automático en API | No | programada |
| costo | DecimalField | 12 dígitos, 2 decimales | No al crear | No | 0.00 |
| creado_por | ForeignKey | N/A | Automático en API | No | Ninguno |

#### id

Clave primaria autogenerada, entero positivo, de solo lectura en API.

#### mascota

- `ForeignKey(Mascota, on_delete=PROTECT, related_name="citas")`.
- Columna PostgreSQL: `mascota_id`; almacena su clave primaria.
- `null=False`, `blank=False`; obligatorio, no único; debe referenciar una mascota existente.
- La API recibe un ID entero, no un objeto anidado.
- Exigir en la API una mascota del usuario autenticado, incluso si PATCH omite una relación histórica ajena.

#### fecha_hora

- `DateTimeField(null=False, blank=False)`; sin valor predeterminado; no único individualmente.
- Formato ISO 8601; el frontend debe enviar preferiblemente desplazamiento horario explícito.
- Al crear debe ser estrictamente posterior a `timezone.now()`.
- No puede coincidir con otra cita programada de la misma mascota.
- La restricción de fecha futura se exige al crear. No impedir modificar otros campos de una cita antigua únicamente porque su fecha ya pasó.
- Ejemplo: `2026-12-15T14:30:00-05:00` (sustituir por una fecha futura al probar).

#### motivo

- `TextField(max_length=500, null=False, blank=False)`; sin valor predeterminado, no único.
- Admite texto con espacios, tildes y saltos de línea.
- No admite valores vacíos o compuestos únicamente por espacios.
- Validar longitud máxima en modelo y serializador. Mantener `MaxLengthValidator(500)` en el modelo con mensaje en español para que `full_clean()` compruebe el límite.
- Ejemplo: `Vacunación anual y revisión general`.

#### estado

- `CharField(max_length=10, null=False, blank=False, default="programada")`.
- Implementar mediante `TextChoices`.

| Valor almacenado | Etiqueta visible |
|---|---|
| programada | Programada |
| atendida | Atendida |
| cancelada | Cancelada |

Toda cita creada mediante API comienza en estado programada. El campo es de solo lectura en los serializadores; no puede establecerse o modificarse mediante POST, PUT o PATCH convencionales. En la API únicamente cambia por la acción cancelar. Django Admin puede gestionar el estado atendida. No implementar una acción adicional para marcar citas como atendidas.

| Estado actual | Estado solicitado | Permitido en API |
|---|---|---|
| programada | cancelada | Sí, mediante cancelar |
| programada | atendida | No |
| atendida | cancelada | No |
| atendida | programada | No |
| cancelada | programada | No |
| cancelada | atendida | No |
| cancelada | cancelada | No |

No implementar reapertura de citas canceladas.

#### costo

- `DecimalField(max_digits=12, decimal_places=2, null=False, blank=False, default=Decimal("0.00"))`.
- Mínimo: `0.00`; máximo: `9999999999.99`.
- Moneda: pesos colombianos (COP). No utilizar FloatField.
- Rechazar negativos, más de dos cifras decimales o valores que excedan la precisión.
- Representar en API como cadena decimal con dos cifras decimales, por ejemplo `"45000.00"`.
- Si se omite al crear, utilizar 0.00; si se omite en PATCH, conservar el existente.

#### creado_por

Referencia al usuario Django que registró la cita, conforme al apartado 4.

#### Reglas de negocio

- Cada cita pertenece a exactamente una mascota; una mascota puede tener múltiples citas.
- Dos mascotas diferentes pueden tener citas a la misma fecha y hora.
- Una mascota no puede tener dos citas programadas exactamente a la misma fecha y hora.
- Las citas canceladas o atendidas no participan en la unicidad condicional de citas programadas.
- Costo no negativo; estado inicial programada en API.
- Solo el creador puede cancelar la cita mediante API.
- No añadir restricciones sobre horarios de atención, duración de citas o disponibilidad de veterinarios.

## 6. Relaciones e integridad referencial

### 6.1. Cardinalidades

| Entidad origen | Entidad destino | Cardinalidad | Eliminación |
|---|---|---|---|
| Usuario Django | IdentidadFirebase | 1:0..1 | CASCADE |
| Usuario Django | Propietario | 1:0..N | PROTECT |
| Usuario Django | Mascota | 1:0..N | PROTECT |
| Usuario Django | Cita | 1:0..N | PROTECT |
| Propietario | Mascota | 1:0..N | PROTECT |
| Mascota | Cita | 1:0..N | PROTECT |

### 6.2. Relaciones inversas

| Modelo | Relación | related_name |
|---|---|---|
| IdentidadFirebase | usuario | identidad_firebase |
| Propietario | creado_por | propietarios_creados |
| Mascota | creado_por | mascotas_creadas |
| Cita | creado_por | citas_creadas |
| Mascota | propietario | mascotas |
| Cita | mascota | citas |

### 6.3. Reglas de eliminación

- Eliminar un propietario no debe eliminar automáticamente sus mascotas; eliminar una mascota no debe eliminar sus citas.
- Eliminar un usuario Django no debe eliminar sus registros veterinarios.
- Utilizar PROTECT en las relaciones del dominio. Solo la identidad auxiliar Firebase utiliza CASCADE respecto al usuario Django.
- Comprobar permisos de propiedad antes de intentar eliminar.
- Las eliminaciones bloqueadas por dependencias deben responder HTTP 400, con mensaje en español; no devolver 500 por `ProtectedError`.

Ejemplo:

```json
{"detail": "No se puede eliminar el propietario porque tiene mascotas asociadas."}
```

La finalidad de PROTECT es evitar la eliminación indirecta de registros creados por otras personas.

## 7. Validaciones y restricciones

### 7.1. Propietario

| Campo | Validación |
|---|---|
| nombre | Obligatorio, máximo 150 caracteres |
| documento | Obligatorio, máximo 30 caracteres, único |
| telefono | Obligatorio, máximo 20 caracteres, formato permitido |
| correo | Opcional, formato válido, máximo 254 caracteres |
| creado_por | Solo lectura, asignado por el servidor |

### 7.2. Mascota

| Campo | Validación |
|---|---|
| nombre | Obligatorio, máximo 100 caracteres |
| especie | Valor perteneciente a TextChoices |
| raza | Opcional, máximo 100 caracteres |
| fecha_nacimiento | Fecha válida, no futura |
| propietario | ID de propietario existente |
| creado_por | Solo lectura, asignado por el servidor |

### 7.3. Cita

| Campo | Validación |
|---|---|
| mascota | ID de mascota existente |
| fecha_hora | Fecha futura al crear; sin duplicar citas programadas de la misma mascota |
| motivo | Obligatorio, máximo 500 caracteres |
| estado | Solo lectura |
| costo | Mayor o igual a cero, precisión decimal válida |
| creado_por | Solo lectura, asignado por el servidor |

### 7.4. Restricciones en PostgreSQL

- Unicidad de documento de propietario.
- Unicidad de UID de Firebase y de la relación OneToOne con usuario.
- UID no vacío.
- Costo de cita mayor o igual a cero (`CheckConstraint`, `cita_costo_no_negativo`).
- `UniqueConstraint` condicional sobre mascota y fecha_hora cuando estado sea programada (`unique_cita_programada_mascota_fecha`).

Validar duplicados previamente en el serializador para devolver mensajes comprensibles. Las restricciones deben impedir duplicados incluso cuando dos peticiones concurrentes superen la validación previa.

Manejar conflictos de integridad conocidos dentro de transacciones adecuadas y devolver HTTP 400. No ocultar errores inesperados mediante capturas genéricas de excepciones.

### 7.5. Actualizaciones

- PUT debe exigir campos obligatorios editables según el contrato.
- PATCH permite enviar únicamente campos a modificar.
- Para validaciones de múltiples campos, utilizar valores existentes cuando no se envíen; excluir la instancia actual al comprobar duplicados.
- No modificar creado_por ni estado mediante actualizaciones convencionales ni restablecer campos omitidos en PATCH.
- Proteger modificaciones concurrentes para no restaurar accidentalmente el estado previo de una cita cancelada.
- No asumir que ModelSerializer ejecuta automáticamente `full_clean()`; garantizar las validaciones en la capa correspondiente.

### 7.6. Mensajes de error

Las validaciones de negocio deben responder HTTP 400 con mensajes en español asociados al campo correspondiente.

```json
{"documento": ["Ya existe un propietario con este documento."]}
```

```json
{"fecha_nacimiento": ["La fecha de nacimiento no puede ser futura."]}
```

```json
{"fecha_hora": ["La fecha y hora de la cita deben estar en el futuro."]}
```

```json
{"fecha_hora": ["La mascota ya tiene una cita programada para esta fecha y hora."]}
```

```json
{"costo": ["El costo de la cita no puede ser negativo."]}
```

Los errores generales de autenticación, autorización y eliminación pueden utilizar el campo `detail`.

## 8. Serializadores

Implementar un `ModelSerializer` por cada modelo: `PropietarioSerializer`, `MascotaSerializer` y `CitaSerializer`.

### 8.1. Convenciones

- Declarar `fields` explícitamente; no utilizar `fields = "__all__"`.
- Implementar campos derivados mediante `source` y declararlos de solo lectura.
- Representar relaciones mediante identificadores enteros; no implementar escrituras anidadas.
- Validar longitudes, obligatoriedad, formatos y reglas de negocio con mensajes en español.
- No exponer credenciales ni información interna de autenticación.
- Respetar `docs/API.md` como contrato de intercambio con el frontend.

### 8.2. PropietarioSerializer

| Campo | Tipo JSON | Acceso |
|---|---|---|
| id | number | Lectura |
| nombre | string | Lectura y escritura |
| documento | string | Lectura y escritura |
| telefono | string | Lectura y escritura |
| correo | string | Lectura y escritura |
| creado_por | number | Lectura |
| creador_nombre | string | Lectura |

Ejemplo de creación:

```json
{
  "nombre": "Carlos Martínez",
  "documento": "DOC-000001",
  "telefono": "+573000000001",
  "correo": "carlos@example.com"
}
```

Ejemplo de respuesta:

```json
{
  "id": 1,
  "nombre": "Carlos Martínez",
  "documento": "DOC-000001",
  "telefono": "+573000000001",
  "correo": "carlos@example.com",
  "creado_por": 3,
  "creador_nombre": "Usuario de prueba"
}
```

### 8.3. MascotaSerializer

| Campo | Tipo JSON | Acceso |
|---|---|---|
| id | number | Lectura |
| nombre | string | Lectura y escritura |
| especie | string | Lectura y escritura |
| raza | string | Lectura y escritura |
| fecha_nacimiento | string | Lectura y escritura |
| propietario | number | Lectura y escritura |
| propietario_nombre | string | Lectura |
| creado_por | number | Lectura |
| creador_nombre | string | Lectura |

Ejemplo de creación:

```json
{
  "nombre": "Max",
  "especie": "perro",
  "raza": "Labrador",
  "fecha_nacimiento": "2022-05-18",
  "propietario": 1
}
```

Ejemplo de respuesta:

```json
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
```

### 8.4. CitaSerializer

| Campo | Tipo JSON | Acceso |
|---|---|---|
| id | number | Lectura |
| mascota | number | Lectura y escritura |
| mascota_nombre | string | Lectura |
| fecha_hora | string | Lectura y escritura |
| motivo | string | Lectura y escritura |
| estado | string | Lectura |
| costo | string decimal | Lectura y escritura |
| creado_por | number | Lectura |
| creador_nombre | string | Lectura |

Ejemplo de creación:

```json
{
  "mascota": 2,
  "fecha_hora": "2026-12-15T14:30:00-05:00",
  "motivo": "Vacunación anual",
  "costo": "45000.00"
}
```

Ejemplo de respuesta:

```json
{
  "id": 5,
  "mascota": 2,
  "mascota_nombre": "Max",
  "fecha_hora": "2026-12-15T14:30:00-05:00",
  "motivo": "Vacunación anual",
  "estado": "programada",
  "costo": "45000.00",
  "creado_por": 3,
  "creador_nombre": "Usuario de prueba"
}
```

Sustituir las fechas de ejemplo por fechas futuras válidas al ejecutar pruebas de creación.

### 8.5. Campos derivados mediante source

| Serializador | Campo | Source |
|---|---|---|
| PropietarioSerializer | creador_nombre | creado_por.get_full_name |
| MascotaSerializer | propietario_nombre | propietario.nombre |
| MascotaSerializer | creador_nombre | creado_por.get_full_name |
| CitaSerializer | mascota_nombre | mascota.nombre |
| CitaSerializer | creador_nombre | creado_por.get_full_name |

Son exclusivamente de lectura; no crear columnas adicionales en PostgreSQL. Utilizar «Usuario» como nombre alternativo cuando no exista un nombre completo disponible.

### 8.6. Protección de campos

`id`, `creado_por`, `creador_nombre`, `propietario_nombre`, `mascota_nombre` y `estado` no deben ser modificables desde el cliente. Si el cliente envía un campo de solo lectura, no utilizar su valor para modificar el modelo.

## 9. API REST

### 9.1. ViewSets

Implementar `PropietarioViewSet`, `MascotaViewSet` y `CitaViewSet` mediante `ModelViewSet` y `DefaultRouter` bajo `/api/`.

### 9.2. Endpoints

| Método | Endpoint | Autenticación |
|---|---|---|
| GET | /api/ | Sí, solo registros propios |
| GET | /api/propietarios/ | Sí, solo registros propios |
| POST | /api/propietarios/ | Sí |
| GET | /api/propietarios/{id}/ | Sí, solo registros propios |
| PUT | /api/propietarios/{id}/ | Sí, creador |
| PATCH | /api/propietarios/{id}/ | Sí, creador |
| DELETE | /api/propietarios/{id}/ | Sí, creador |
| GET | /api/mascotas/ | Sí, solo registros propios |
| POST | /api/mascotas/ | Sí |
| GET | /api/mascotas/{id}/ | Sí, solo registros propios |
| PUT | /api/mascotas/{id}/ | Sí, creador |
| PATCH | /api/mascotas/{id}/ | Sí, creador |
| DELETE | /api/mascotas/{id}/ | Sí, creador |
| GET | /api/mascotas/{id}/historial/ | Sí, solo registros propios |
| GET | /api/citas/ | Sí, solo registros propios |
| POST | /api/citas/ | Sí |
| GET | /api/citas/{id}/ | Sí, solo registros propios |
| PUT | /api/citas/{id}/ | Sí, creador |
| PATCH | /api/citas/{id}/ | Sí, creador |
| DELETE | /api/citas/{id}/ | Sí, creador |
| POST | /api/citas/{id}/cancelar/ | Sí, creador |
| GET | /api/yo/ | Sí |
| GET | /api/docs/ | No |
| GET | /api/schema/ | No |
| GET/POST | /admin/ | Autenticación Django |

### 9.3. Consultas

- Filtrar lecturas por creado_por=request.user antes de búsqueda, filtros y paginación.
- GET/HEAD de detalle ajeno o inexistente: 404. Las escrituras de detalle localizan el objeto sin filtro de autoría para que el permiso por objeto responda 403; los filtros de consulta no deben interferir.
- Utilizar permisos de objeto para impedir modificaciones de registros ajenos.
- Utilizar `select_related` para relaciones necesarias en los serializadores; evitar consultas N+1.
- Utilizar `get_object()` en operaciones de detalle y acciones personalizadas.
- Mantener ordenación estable.

### 9.4. Referencias históricas y metadatos

Conservar registros y autorías. Una relación ajena se representa con null en su ID y nombre derivado. Nulabilidad solo de salida: las entradas exigen relación propia válida. PATCH histórico debe repararla, incluso si la omite. Cancelación y eliminación mantienen autoría y PROTECT. No buscar por nombres relacionados ajenos ni ofrecerlos como opciones. Sin request, opciones vacías. Las restricciones globales permanecen: un error de documento duplicado, horario ocupado o dependencia puede indicar indisponibilidad, sin identificar al autor ni al registro conflictivo.

## 10. Paginación

Configurar globalmente `PageNumberPagination` con `PAGE_SIZE=10`. Los conteos y páginas describen solo resultados propios después de filtros.

```json
{
  "count": 25,
  "next": "https://api.example.com/api/citas/?page=2",
  "previous": null,
  "results": []
}
```

El ejemplo muestra la estructura; en una respuesta real, results contiene los registros de la página correspondiente.

| Campo | Descripción |
|---|---|
| count | Número total de registros que cumplen la consulta |
| next | URL de la siguiente página o null |
| previous | URL de la página anterior o null |
| results | Registros de la página actual |

- Máximo diez registros por página; utilizar `page` como parámetro.
- Aplicar filtros, búsqueda y ordenación antes de paginar.
- Listas vacías: `results=[]`, `count=0` cuando no hay coincidencias.
- No implementar una paginación manual diferente para cada modelo.
- Aplicar la paginación también al historial, para recuperar todas las citas mediante páginas y conservar el formato de listas acordado en API.md.

## 11. Filtros, búsqueda y ordenación

Utilizar `DjangoFilterBackend`, `SearchFilter` y `OrderingFilter` según corresponda.

### 11.1. Citas

| Parámetro de filtro | Tipo | Comportamiento |
|---|---|---|
| estado | string | Coincidencia exacta |
| mascota | integer | ID de mascota |
| fecha_hora__date__gte | date | Fecha igual o posterior |
| fecha_hora__date__lte | date | Fecha igual o anterior |

Fechas de filtro: `YYYY-MM-DD`, considerando la zona horaria del proyecto; límites inclusivos. Implementar filtros mediante django-filter.

Búsqueda (`search`): `motivo`, `mascota__nombre`. Admitir coincidencias parciales sin distinguir mayúsculas y minúsculas.

Ordenación (`ordering`): `fecha_hora`, `costo`. Orden predeterminado por fecha_hora ascendente e id de desempate. Utilizar el signo menos para orden descendente. Mantener ordenación estable también cuando se solicite un orden distinto.

```http
GET /api/citas/?estado=programada
GET /api/citas/?mascota=2
GET /api/citas/?search=vacunacion
GET /api/citas/?ordering=-costo
GET /api/citas/?ordering=fecha_hora
GET /api/citas/?page=2
GET /api/citas/?fecha_hora__date__gte=2026-12-01
GET /api/citas/?fecha_hora__date__lte=2026-12-31
```

Los parámetros deben poder combinarse.

### 11.2. Propietarios

Búsqueda (`search`): nombre y documento. Orden predeterminado: id ascendente.

```http
GET /api/propietarios/?search=Carlos
```

### 11.3. Mascotas

Búsqueda (`search`): nombre y raza. Filtro: especie. Orden predeterminado: id ascendente.

```http
GET /api/mascotas/?especie=perro&search=Max
```

No agregar filtros no solicitados sin justificación.

## 12. Acciones personalizadas

### 12.1. Historial de mascota

Método GET. Endpoint `/api/mascotas/{id}/historial/`. Implementar mediante `@action(detail=True, methods=["get"])`.

Objetivo: consultar todas las citas propias de una mascota propia, independientemente de su estado.

- Exigir autenticación: get_object() busca solo mascotas propias y devuelve 404 para ajenas o inexistentes. Incluir únicamente citas creadas por el usuario autenticado.
- Consultar exclusivamente las citas propias relacionadas con la mascota propia solicitada, incluyendo programadas, atendidas y canceladas.
- Utilizar CitaSerializer; incluir identificador, estado y creador de cada cita.
- Ordenar por fecha_hora e id.
- Utilizar paginación global; todas las citas deben ser recuperables mediante las páginas.
- Permitir que el frontend identifique qué citas puede cancelar.

| Código | Significado |
|---|---|
| 200 | Historial obtenido correctamente |
| 401 | Token inválido, si se presenta uno |
| 404 | Mascota inexistente |

Mascota sin citas: HTTP 200 con `count=0` y `results=[]`.

### 12.2. Cancelar cita

Método POST. Endpoint `/api/citas/{id}/cancelar/`. Implementar mediante `@action(detail=True, methods=["post"])`.

Objetivo: cambiar el estado de programada a cancelada. No requiere cuerpo en la petición.

- Exigir autenticación Firebase; obtener la cita mediante get_object() y comprobar que el usuario sea su creador.
- Solo permitir cancelar citas programadas. No permitir cancelar atendidas ni previamente canceladas.
- No modificar fecha_hora, costo, mascota, motivo ni creado_por.
- Ejecutar la transición atómicamente mediante bloqueo de fila o actualización condicional equivalente.
- Evitar que dos peticiones concurrentes cancelen exitosamente la misma cita.
- Devolver la cita actualizada mediante CitaSerializer en caso de éxito.

| Código | Significado |
|---|---|
| 200 | Cita cancelada correctamente |
| 400 | Estado incompatible con cancelación |
| 401 | Token ausente o inválido |
| 403 | Usuario no creó la cita |
| 404 | Cita inexistente |

Ejemplo de error:

```json
{"estado": ["Solo se pueden cancelar citas programadas."]}
```

## 13. Autenticación

### 13.1. Flujo general

1. El frontend autentica al usuario mediante Google y Firebase Authentication.
2. Firebase proporciona un ID token.
3. El frontend envía el token en el encabezado Authorization.
4. Django verifica el token mediante Firebase Admin SDK.
5. Django obtiene el UID verificado.
6. Django consulta o crea IdentidadFirebase y el usuario correspondiente.
7. El usuario Django queda disponible mediante request.user.
8. DRF evalúa los permisos antes de ejecutar la operación.

```http
Authorization: Bearer ID_TOKEN
```

### 13.2. FirebaseAuthentication

Implementar una clase basada en `BaseAuthentication` de DRF. Inicializar Firebase Admin SDK de forma diferida y segura, sin conexiones externas durante la importación ni inicializaciones duplicadas. Utilizar FIREBASE_PROJECT_ID y FIREBASE_SERVICE_ACCOUNT_JSON desde settings; verificar coherencia del proyecto. Django debe arrancar y ejecutar pruebas sin credenciales reales.

Responsabilidades:

- Leer Authorization, identificar esquema Bearer y extraer ID token.
- Verificar mediante Firebase Admin SDK; validar firma, expiración, emisor y audiencia, y pertenencia al proyecto autorizado.
- Comprobar que el proveedor de autenticación sea Google.
- Utilizar `check_revoked=True` para verificar revocación y cuentas Firebase deshabilitadas.
- Rechazar usuarios Django inactivos.
- Obtener únicamente información verificada; resolver el usuario mediante IdentidadFirebase.
- Implementar `authenticate_header()` para devolver `Bearer` y garantizar el 401 correspondiente.
- No implementar algoritmos criptográficos manualmente ni confiar en una simple decodificación.

### 13.3. Comportamientos de autenticación

| Situación | Resultado |
|---|---|
| Lectura veterinaria sin token | 401 sin inicializar Firebase |
| Escritura sin token | 401 |
| Token malformado, alterado o expirado | 401 |
| Token de otro proyecto o proveedor no permitido | 401 |
| Token revocado o cuenta Firebase deshabilitada | 401 |
| Usuario Django inactivo | 401 |
| Token válido | Autenticar usuario |
| Usuario autenticado sin permiso | 403 |
| Verificación no disponible o configuración Firebase inválida | 503 en operaciones que requieren verificación |

Rechazar tokens inválidos incluso en Swagger/OpenAPI, que permiten acceso anónimo. No convertir una petición con token inválido en anónima.

Si el servicio de verificación falla, devolver un error controlado en español sin aceptar el token ni exponer información interna. La comprobación de revocación requiere acceso a Firebase; no omitirla cuando haya un fallo de disponibilidad.

### 13.4. Restricciones

- No implementar un endpoint de login propio ni generar un segundo sistema JWT.
- No autenticar únicamente por correo.
- No almacenar tokens ni contraseñas de Google.
- No otorgar privilegios administrativos desde Firebase.
- No utilizar SessionAuthentication ni BasicAuthentication como mecanismos alternativos para la API protegida.
- Mantener separada la autenticación tradicional de Django Admin.
- No imprimir tokens o credenciales en logs, excepciones o respuestas.

### 13.5. Usuario actual

Método GET. Endpoint `/api/yo/`. Requiere autenticación Firebase; utilizar request.user y respetar API.md.

```json
{
  "id": 3,
  "nombre": "Usuario de prueba",
  "correo": "usuario@example.com"
}
```

| Campo | Tipo | Descripción |
|---|---|---|
| id | number | Identificador del usuario Django |
| nombre | string | Nombre visible del usuario autenticado; alternativa «Usuario» |
| correo | string | Correo del usuario autenticado |

El identificador debe coincidir con el tipo de creado_por. El frontend compara estos valores para determinar qué registros puede modificar o cancelar. No devolver UID, username interno, contraseña, token ni información administrativa.

## 14. Permisos

Implementar `IsOwnerOrReadOnly`.

### 14.1. Matriz de permisos

| Operación | Visitante | Creador | Otro usuario autenticado |
|---|---:|---:|---:|
| GET detalle | 401 | 200 | 404 |
| POST | 401 | 201 | 201 |
| PUT | 401 | 200 | 403 |
| PATCH | 401 | 200 | 403 |
| DELETE | 401 | 204 | 403 |
| Acción POST | 401 | 200 | 403 |

Códigos para operaciones válidas sobre recursos existentes y sin restricciones adicionales de negocio. Todos los recursos veterinarios, /api/ y /api/yo/ requieren autenticación.

### 14.2. Reglas

- GET, HEAD y OPTIONS ordinarios veterinarios requieren autenticación. El middleware puede responder preflight CORS sin token, pero la petición efectiva siempre exige autenticación.
- Crear registros requiere autenticación; cualquier usuario autenticado puede crear.
- Solo el creador puede modificar, eliminar o cancelar su cita.
- Comprobar permisos sobre el objeto; comparar `obj.creado_por_id` con `request.user.pk`.
- Token ausente en operación protegida: 401. Usuario autenticado sin permiso: 403.
- Lecturas ajenas: 404; escrituras ajenas: 403 mediante permiso por objeto, sin filtros de detalle que alteren ese resultado.
- No confiar en restricciones visuales del frontend.
- No establecer excepciones para superusuarios dentro de la API.
- Django Admin conserva su sistema de permisos.

### 14.3. Asignación del creador

Utilizar `perform_create()` en los ViewSets para asignar creado_por desde request.user. No aceptar el identificador del creador procedente de datos enviados por el cliente.

## 15. Administración

### 15.1. Usuarios

Conservar el administrador estándar del modelo User. Registrar IdentidadFirebase para consulta.

- list_display: id, usuario, firebase_uid.
- search_fields: firebase_uid, usuario__username, usuario__email.
- No permitir crear, modificar, reasignar ni eliminar manualmente asociaciones desde Django Admin. Proteger la continuidad de identidad del usuario.

### 15.2. Propietario

- list_display: id, nombre, documento, telefono, correo, creado_por.
- search_fields: nombre, documento, telefono, correo.

### 15.3. Mascota

- list_display: id, nombre, especie, raza, fecha_nacimiento, propietario, creado_por.
- search_fields: nombre, raza, propietario__nombre.
- list_filter: especie.

### 15.4. Cita

- list_display: id, mascota, fecha_hora, motivo, estado, costo, creado_por.
- search_fields: motivo, mascota__nombre.
- list_filter: estado, fecha_hora.

### 15.5. Reglas administrativas

Registrar los tres modelos veterinarios. Mantener autenticación con usuario y contraseña de Django. Asignar el administrador autenticado como creador al registrar entidades y conservar el creador original durante ediciones. Respetar restricciones de integridad y aplicar validaciones de negocio correspondientes también en formularios administrativos. Permitir gestionar el estado atendida desde Admin. No implementar personalizaciones visuales innecesarias.

## 16. Documentación

Configurar Swagger mediante drf-spectacular.

- Título: API Clínica Veterinaria.
- Versión inicial histórica: 1.0.0. Contrato privado actual: 2.0.0.
- Swagger: `/api/docs/`.
- Esquema OpenAPI: `/api/schema/`.
- Ambas rutas deben seguir siendo públicas.

Documentar endpoints, métodos HTTP, campos obligatorios y opcionales, campos de solo lectura, tipos y longitudes, valores permitidos, formatos de fecha y costo, filtros, búsqueda, ordenación, paginación, autenticación Bearer, acciones personalizadas, ejemplos de peticiones y respuestas 200, 201, 204, 400, 401, 403 y 404, así como 503 cuando corresponda.

Registrar una extensión de autenticación de drf-spectacular para FirebaseAuthentication con `type: http`, `scheme: bearer` y `bearerFormat: JWT`.

Mantener actualizado `docs/API.md` como contrato con el frontend.

## 17. Configuración y despliegue

### 17.1. Desarrollo local

| Parámetro | Valor |
|---|---|
| Python | 3.13 |
| Django | 5.2 LTS |
| Base de datos | clinica_veterinaria |
| Usuario PostgreSQL | veterinaria_user |
| Host PostgreSQL | localhost |
| Puerto PostgreSQL | 5433 |
| Puerto Django | 8000 |
| Puerto frontend | 5173 |

No incluir contraseñas reales en este documento. La conexión se obtiene de DATABASE_URL. La configuración local de Psycopg y libpq específica de Windows no debe incorporarse a settings.py ni a archivos de despliegue.

### 17.2. Variables de entorno

| Variable | Propósito | Secreta |
|---|---|---|
| SECRET_KEY | Seguridad interna de Django | Sí |
| DEBUG | Modo de depuración | No |
| ALLOWED_HOSTS | Hosts autorizados | No |
| DATABASE_URL | Conexión PostgreSQL | Sí |
| CORS_ALLOWED_ORIGINS | Orígenes web autorizados | No |
| CSRF_TRUSTED_ORIGINS | Orígenes CSRF autorizados | No |
| FIREBASE_PROJECT_ID | Identificador del proyecto Firebase | No |
| FIREBASE_SERVICE_ACCOUNT_JSON | Credenciales privadas de Firebase | Sí |

Mantener `.env.example` como plantilla pública sin credenciales. El archivo `.env` real no debe incluirse en Git. No compartir credenciales privadas de Firebase Admin con el frontend. Mantener las variables públicas de configuración de React separadas de los secretos del backend.

### 17.3. Producción

- Backend desplegado en Render; frontend en Vercel.
- PostgreSQL como base de datos de producción.
- DEBUG=False.
- ALLOWED_HOSTS explícito.
- CORS limitado a orígenes autorizados; configurar CSRF_TRUSTED_ORIGINS cuando corresponda.
- HTTPS.
- Gunicorn como servidor de producción; WhiteNoise para archivos estáticos.
- Variables de entorno configuradas en Render; credenciales Firebase almacenadas de manera privada.
- `render.yaml` ubicado en la raíz, con `rootDir: backend`.
- `build.sh` ubicado en backend/.
- Ejecutar migraciones durante el proceso de despliegue y recopilar archivos estáticos.
- No utilizar localhost en comunicación entre servicios de producción.
- Usar el mismo proyecto Firebase grupal en frontend y backend; habilitar Google y configurar dominios autorizados.
- No almacenar secretos en el repositorio ni en su historial.
- Acordar la URL de producción y la variable `VITE_API_URL` según `docs/API.md`: URL base del backend sin `/api/` final.

### 17.4. Datos de prueba

La API desplegada debe contener como mínimo cinco propietarios, cinco mascotas y cinco citas.

Utilizar exclusivamente datos ficticios. Aunque las lecturas ahora requieren autenticación, no registrar documentos, teléfonos, correos personales ni información clínica real de propietarios o pacientes.

Generar datos que permitan comprobar diferentes especies, propietarios, estados de citas, costos y creadores. No eliminar registros existentes al cargar datos de prueba sin autorización.

## 18. Pruebas automatizadas

Utilizar herramientas de pruebas de Django y Django REST Framework. Organizar las pruebas por responsabilidad. Mantener las pruebas anteriores sin eliminarlas ni debilitarlas.

### 18.1. Identidad

- Creación de IdentidadFirebase.
- Unicidad de firebase_uid y de la relación OneToOne.
- Rechazo de UID vacío.
- Usuario administrativo sin IdentidadFirebase.
- Creación de usuarios Firebase sin contraseña utilizable ni privilegios administrativos.
- Recuperación del mismo usuario a partir del mismo UID.
- Impedir asociación por coincidencia de correo; usuarios distintos con el mismo correo.
- Rechazo de usuarios inactivos.
- Creación concurrente de identidad sin usuarios huérfanos, comprobada en PostgreSQL.

### 18.2. Modelos veterinarios

- Creación válida de Propietario; documento duplicado.
- Creación válida de Mascota; valores permitidos de especie; relaciones con propietarios.
- Creación válida de Cita; costo y estado predeterminados.
- Restricción de costos negativos y de citas programadas duplicadas.
- Límite de motivo: 500 caracteres aceptados, 501 rechazados.
- Protección frente a eliminaciones de registros relacionados.
- Asignación válida de creado_por y conservación del creador en Django Admin.

### 18.3. Serializadores

- Campos obligatorios ausentes, textos demasiado largos y cadenas vacías.
- Correo inválido, teléfono inválido, documento duplicado.
- Especie inválida y fecha de nacimiento futura.
- Propietario o mascota ajena o inexistente: mismo 400 por campo. PATCH valida la relación efectiva.
- Fecha de cita pasada al crear.
- Costo negativo y precisión inválida.
- Citas programadas duplicadas.
- Representación de los tres modelos y campos derivados.
- Actualizaciones parciales, valores predeterminados y campos opcionales.
- Manipulación de creado_por y estado.
- Evitar restaurar accidentalmente un estado modificado concurrentemente.

### 18.4. Autenticación y permisos

- GET/HEAD/OPTIONS ordinarios veterinarios y /api/ sin token: 401; Swagger/OpenAPI: 200.
- POST sin token: 401.
- Encabezados Authorization malformados; tokens alterados, expirados, de otro proyecto o proveedor distinto de Google: 401.
- Tokens revocados y cuentas Firebase deshabilitadas: 401.
- Token válido: autenticación correcta.
- GET /api/yo/ sin token: 401; con token: 200.
- POST autenticado: 201.
- PATCH, DELETE y cancelación por otro usuario: 403.
- Modificación por creador: 200; eliminación por creador: 204.
- Conservación del creador original.
- Fallos de configuración o disponibilidad de Firebase: rechazo seguro y 503 cuando se requiere verificación.
- Comprobar que no existan mecanismos alternativos de autenticación de la API protegida y que Django Admin conserve su autenticación tradicional.

Simular la verificación Firebase mediante mocks. Las pruebas automatizadas no deben requerir credenciales reales ni conexiones externas. Realizar comprobaciones de integración adicionales con tokens reales mediante Bruno.

### 18.5. API y acciones

- CRUD de los tres modelos.
- Paginación de diez registros y formato count, next, previous, results.
- Búsqueda de propietarios.
- Búsqueda y filtro de mascotas.
- Filtros y ordenación de citas.
- Historial propio de todos los estados, citas ajenas excluidas, vacío, mascota ajena o inexistente 404.
- Cancelación exitosa, de cita atendida, repetida y concurrente.
- Conflictos de eliminación y de integridad conocidos con respuesta controlada.

### 18.6. Ejecución

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
```

Ejecutar `herramientas/verificar.py` si se dispone del script de la plantilla original. No desactivar autenticación, permisos o validaciones para hacer pasar pruebas. Ejecutar pruebas sobre una base de datos de pruebas de PostgreSQL, no sobre datos de producción.

## 19. Bruno y evidencias

### 19.1. Colección

Ubicación: `colecciones/clinica-veterinaria/`.

Organización propuesta:

- environments/
- autenticacion/
- propietarios/
- mascotas/
- citas/
- seguridad/

### 19.2. Entornos

Crear entornos Local y Produccion.

| Variable | Propósito |
|---|---|
| base_url | URL del backend |
| token_usuario_a | Token del primer usuario |
| token_usuario_b | Token del segundo usuario |
| propietario_id | Propietario de prueba |
| mascota_id | Mascota de prueba |
| cita_id | Cita de prueba |

Configurar tokens como variables secretas de Bruno. No guardar valores reales en archivos versionados.

### 19.3. Evidencias obligatorias

Las capturas se realizan contra la URL pública de Render, utilizando dos cuentas Google diferentes.

| Archivo | Operación | Resultado |
|---|---|---|
| 01-sin-token-401.png | POST /api/citas/ sin token | 401 |
| 02-con-token-201.png | Mismo POST con token válido del usuario A | 201 |
| 03-otro-usuario-403.png | PATCH sobre la cita creada, con token del usuario B | 403 |

Procedimiento:

1. Preparar un cuerpo válido para crear una cita, con mascota existente y fecha futura.
2. Ejecutar POST sin token y capturar 401.
3. Repetir exactamente el mismo POST con token del usuario A y capturar 201.
4. Guardar el identificador de la cita creada.
5. Intentar modificar esa misma cita con token del usuario B y capturar 403.

Las capturas deben mostrar método, URL de producción y código de respuesta. No mostrar tokens reales, contraseñas ni credenciales privadas. Guardar capturas en `evidencias/`.

### 19.4. Comprobaciones adicionales

Token alterado, GET propio y ajeno, GET sin token, GET /api/yo/, edición por creador, validaciones de negocio, cancelación por otro usuario y por creador, paginación, filtros y búsqueda. No ejecutar eliminaciones destructivas sobre datos de producción sin autorización.

## 20. Criterios de aceptación

### 20.1. Infraestructura

- [ ] Django configurado correctamente.
- [ ] PostgreSQL obligatorio.
- [ ] Variables de entorno protegidas.
- [ ] Migraciones consistentes.
- [ ] Django Admin funcional.

### 20.2. Identidad y seguridad

- [ ] Conservar auth.User.
- [ ] IdentidadFirebase correctamente implementada.
- [ ] UID único y verificado.
- [ ] Creación automática de usuarios.
- [ ] Usuarios Firebase sin contraseña utilizable ni privilegios administrativos.
- [ ] Autenticación Google funcional con tokens reales.
- [ ] GET /api/yo/ funcional.
- [ ] Permisos de propiedad correctamente aplicados.
- [ ] Creado_por protegido.
- [ ] Respuestas 401 y 403 verificadas.
- [ ] Ningún secreto en repositorio ni historial.

### 20.3. API

- [ ] Tres modelos veterinarios implementados.
- [ ] Relaciones y restricciones funcionales.
- [ ] Tres ModelSerializer con fields explícitos.
- [ ] Campos derivados mediante source.
- [ ] Tres ModelViewSet.
- [ ] DefaultRouter bajo /api/.
- [ ] Validaciones con errores en español.
- [ ] CRUD funcional.
- [ ] Paginación global de diez registros.
- [ ] Filtros, búsqueda y ordenación.
- [ ] Historial de mascota.
- [ ] Cancelación de cita.
- [ ] Swagger disponible con documentación Bearer.

### 20.4. Entrega

- [ ] Pruebas automatizadas aprobadas.
- [ ] API desplegada en Render.
- [ ] PostgreSQL operativo en producción.
- [ ] Cinco registros ficticios como mínimo por cada modelo veterinario.
- [ ] Colección Bruno reproducible.
- [ ] Tres evidencias obligatorias disponibles.
- [ ] README.md y docs/API.md actualizados.
- [ ] DECISIONES.md elaborado por los integrantes con sus propias palabras.
- [ ] Repositorio público en GitHub.
- [ ] Commits realizados desde las cuentas individuales.
- [ ] Integración funcional con el frontend.

El backend debe poder utilizarse de manera independiente desde Bruno, Swagger y el frontend.

No implementar funcionalidades adicionales una vez satisfechos los criterios de aceptación, salvo justificación o requisito explícito.
