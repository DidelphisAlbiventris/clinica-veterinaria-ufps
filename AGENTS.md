# Proyecto: Clínica veterinaria

Programación web— UFPS.

Sistema de gestión de propietarios, mascotas y citas veterinarias.

## Arquitectura

Monorepositorio:

- backend/: Django, Django REST Framework y PostgreSQL.
- frontend/: React y Vite.
- docs/: requisitos y contrato de la API.
- colecciones/: colección de peticiones HTTP de Bruno.
- evidencias/: capturas de pruebas en producción.
- .agents/skills/: procedimientos especializados para Codex.

Backend desplegado en Render.
Frontend desplegado en Vercel.
Autenticación mediante Firebase Authentication con Google.

## Requisitos

Consultar docs/REQUISITOS.md para las reglas de negocio y docs/API.md para el contrato de la API.

Modelos de negocio:

- Propietario.
- Mascota.
- Cita.

Recurso principal: citas.

## Comandos del backend

Ejecutar desde backend/ con el entorno virtual activo:

- python manage.py runserver
- python manage.py makemigrations
- python manage.py migrate
- python manage.py check
- python manage.py test

## Convenciones

- Mantener una arquitectura sencilla, utilizando las convenciones de Django.
- Código descriptivo, legible y sin complejidad innecesaria.
- Nombres de dominio, comentarios y mensajes de validación en español.
- Serializadores con fields explícitos.
- Usar ModelViewSet, DefaultRouter y django-filter.
- Paginación global de 10 registros.
- Documentación Swagger en /api/docs/.
- No introducir dependencias sin aprobación.
- No implementar funcionalidades ajenas a los requisitos.

## Seguridad

- Verificar los ID tokens con Firebase Admin SDK.
- Identificar usuarios mediante el UID verificado.
- No confiar en información de identidad enviada por el cliente.
- Asignar creado_por exclusivamente desde request.user.
- No permitir modificaciones de creado_por.
- Lecturas y escrituras veterinarias, incluida /api/, requieren Firebase; Swagger y OpenAPI permanecen públicos.
- Limitar lecturas por creado_por=request.user; detalle ajeno o inexistente: 404.
- Comprobar autoría en has_object_permission para todos los métodos. Escrituras ajenas: 403, sin interferencia de filtros.
- Relaciones ajenas o inexistentes: 400. Ocultar referencias históricas ajenas con null en ID/nombre de respuesta; PATCH debe repararlas.
- Historial: mascota propia y solo citas propias. No reasignar ni eliminar históricos automáticamente.
- Solo el creador puede editar, eliminar o ejecutar acciones POST sobre su registro.
- Impedir eliminaciones indirectas que vulneren los permisos de propiedad.
- Token ausente en operación protegida: 401.
- Token inválido: 401.
- Usuario autenticado sin permiso de escritura: 403; lectura de detalle ajeno: 404.
- Mantener la autenticación tradicional de Django Admin.
- No almacenar contraseñas de Google.
- No exponer tokens, credenciales o secretos.
- No leer, modificar ni mostrar archivos .env reales.
- DEBUG=False en producción.
- CORS restringido a los orígenes autorizados.

## Pruebas HTTP

Utilizar Bruno y almacenar las peticiones en colecciones/.

Usar variables de entorno para las URL y variables secretas para los tokens.

No incluir credenciales ni tokens reales en archivos .bru, capturas o commits.

Las evidencias finales deben realizarse contra la URL de Render.

## Alcance de trabajo

Durante tareas del backend:

- No modificar frontend/.
- No cambiar el contrato de la API sin documentarlo.
- No modificar archivos ajenos a la tarea.
- No realizar refactorizaciones innecesarias.

## Flujo de trabajo

1. Consultar únicamente los requisitos y archivos relevantes.
2. Presentar un plan breve antes de modificar archivos.
3. Esperar aprobación del plan.
4. Implementar el cambio mínimo necesario.
5. Ejecutar las pruebas correspondientes.
6. Reportar cambios, resultados y problemas pendientes.
7. No realizar commits, push o merge sin autorización.

## Economía de contexto

- Evitar explorar el repositorio completo innecesariamente.
- No repetir instrucciones ya documentadas.
- Cargar únicamente las skills relacionadas con la tarea.
- No reproducir archivos completos en las respuestas.
- Evitar explicaciones extensas no solicitadas.
- Detenerse cuando se cumpla el criterio de aceptación.
