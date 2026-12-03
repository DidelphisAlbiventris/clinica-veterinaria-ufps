---
name: render-deployment
description: >-
  Configurar, revisar o diagnosticar despliegue Django/DRF en Render con PostgreSQL, variables de entorno, Gunicorn, archivos estáticos y seguridad de producción.
---

# render-deployment
## Procedimiento
1. Revisar AGENTS.md, render.yaml, backend/requirements.txt, build.sh, settings.py y .env.example según la tarea. Presentar plan antes de modificar.
2. Mantener render.yaml en raíz y rootDir: backend. Verificar comandos de instalación, migración, collectstatic y arranque Gunicorn compatibles con el servicio.
3. Configurar PostgreSQL mediante DATABASE_URL, DEBUG=False y SECRET_KEY externo. Definir ALLOWED_HOSTS, CORS y CSRF según los orígenes reales y el uso de cookies/admin. Configurar HTTPS/proxy y archivos estáticos de forma segura.
4. Mantener configuración Firebase fuera del repositorio. No usar valores reales en .env.example. Validar dependencias y versión de Python antes de fijarlas.
5. Revisar configuración con manage.py check y, bajo configuración equivalente a producción, check --deploy. Revisar migraciones pendientes. No realizar migraciones destructivas sin autorización.
6. Verificar /api/, /api/docs/ y /admin/ en Render; comprobar PostgreSQL y los registros exigidos. Coordinar el origen Vercel con el compañero. Documentar URL pública y configuración necesaria.
7. Informar errores reales de compilación/arranque y cambios realizados; no afirmar que se desplegó sin comprobarlo.

## Límites
No modificar frontend/, crear recursos pagos, publicar secretos ni cambiar infraestructura externa sin autorización. Consultar documentación actual de Render si una opción del servicio no está clara.
