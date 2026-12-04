---
name: bruno-testing
description: >-
  Crear, modificar o revisar colecciones Bruno .bru, variables de entorno, pruebas HTTP manuales y evidencias 401/201/403 contra Render.
---

# bruno-testing
## Procedimiento
1. Consultar docs/API.md y requisitos pertinentes. Presentar plan antes de editar la colección. Autenticar todas las lecturas veterinarias y /api/; Swagger/OpenAPI permanecen públicos. Probar listados propios, detalle ajeno 404, relaciones ajenas 400 e historial propio. Conservar trazabilidad de las evidencias del contrato original.
2. Mantener colecciones/clinica-veterinaria/ organizada por autenticacion, propietarios, mascotas, citas y seguridad. Usar formato compatible con la versión instalada de Bruno.
3. Definir entornos Local y Produccion con base_url e identificadores de prueba. Usar variables secretas de Bruno para token_usuario_a y token_usuario_b; no guardar sus valores en archivos .bru ni en Git.
4. Crear peticiones con métodos, rutas, cuerpos válidos y aserciones de estado/JSON según contrato. Usar fechas futuras para crear citas y datos ficticios.
5. Preparar tres pruebas: POST /api/citas/ sin token (401); mismo POST con usuario A (201); PATCH de esa cita con usuario B (403). Guardar el ID de la cita creada sin guardar tokens. Agregar pruebas de token alterado y cancelación ajena cuando corresponda.
6. Las capturas obligatorias se toman manualmente contra Render: evidencias/01-sin-token-401.png, 02-con-token-201.png y 03-otro-usuario-403.png. Mostrar método, URL y respuesta; ocultar tokens y credenciales.
7. Verificar que la colección pueda compartirse sin secretos. Reportar qué pruebas se ejecutaron y cuáles requieren tokens reales aportados localmente por el usuario.

## Límites
No generar evidencias ficticias, copiar tokens a chats o logs, ni ejecutar escrituras en producción sin autorización. No modificar el backend para adaptar la API a una prueba incorrecta.
