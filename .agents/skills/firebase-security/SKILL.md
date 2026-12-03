---
name: firebase-security
description: >-
  Implementar o auditar Firebase ID tokens, identidad local Django, endpoint /api/yo/, propiedad de registros y permisos de la API.
---

# firebase-security
## Procedimiento
1. Revisar AGENTS.md, requisitos de autenticación y permisos, y el código existente en backend/usuarios/ y config/. Presentar plan antes de editar.
2. Inicializar Firebase Admin SDK con configuración externa; no leer, imprimir ni versionar secretos. Verificar ID tokens del proyecto esperado mediante verify_id_token; nunca confiar en JWT meramente decodificados. Aplicar las reglas de revocación y proveedor acordadas.
3. Sin Authorization, retornar None para permitir lecturas anónimas. Si hay un Bearer inválido, expirado o malformado, rechazar con AuthenticationFailed. No convertir fallos de infraestructura en autenticación exitosa.
4. Identificar al usuario por UID verificado y único; no vincular cuentas únicamente por email. Crear o recuperar de forma segura su representación Django. No asignar privilegios administrativos a usuarios Firebase ni guardar sus contraseñas o tokens.
5. Implementar authenticate_header con Bearer y configurar autenticación DRF sin interferir con Django Admin. GET /api/yo/ requiere sesión y devuelve id, nombre y correo.
6. Permitir métodos seguros anónimos. Exigir sesión en escrituras; comprobar creado_por_id == request.user.pk en edición, borrado y acciones POST sobre objetos. Obtener objetos con self.get_object(). Asignar creado_por exclusivamente en servidor y proteger borrados indirectos.
7. Probar 401 por ausencia de token en operaciones protegidas o token inválido, 403 por registros ajenos y operaciones válidas por su creador. Probar manipulación de creado_por y funcionamiento del admin.

## Límites
No crear login propio, JWT adicionales, rutas de depuración de tokens ni excepciones inseguras para facilitar pruebas. Incorporar los criterios adicionales de seguridad de clase cuando el equipo los documente.
