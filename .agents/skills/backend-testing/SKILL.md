---
name: backend-testing
description: >-
  Crear o ejecutar pruebas automatizadas de Django REST Framework, modelos, restricciones, autenticación, permisos, filtros y acciones veterinarias.
---

# backend-testing
## Procedimiento
1. Identificar el requisito y la prueba relacionada. Leer solo archivos relevantes y presentar plan antes de modificar.
2. Usar TestCase/APITestCase o las herramientas de pruebas ya existentes. Crear datos ficticios, fechas relativas a timezone.now() y usuarios A y B independientes.
3. Probar casos válidos, límites y casos inválidos: fechas, costo, duplicados, choices, relaciones, filtros y paginación. Probar PUT/PATCH con datos omitidos y campos de solo lectura.
4. Probar 200, 201, 204, 400, 401, 403 y 404 según el contrato. Lectura ajena 404; escritura ajena 403 incluso con filtros; relación ajena 400. Probar referencias históricas ocultas, historial propio, cancelación repetida/atendida, HTML/OPTIONS autenticados y preflight CORS sin acceso a datos.
5. Simular el verificador Firebase en pruebas unitarias; comprobar la clase real de autenticación y los encabezados, además de pruebas aisladas de permisos. No confundir force_authenticate con una prueba de verificación de tokens.
6. Verificar propiedad, ausencia de modificaciones tras un rechazo y protección de relaciones. Para concurrencia y restricciones dependientes del motor, ejecutar pruebas pertinentes con PostgreSQL.
7. Ejecutar primero las pruebas afectadas desde backend/; ejecutar suite completa en integración. Informar resultados reales y bloqueos.

## Límites
No debilitar autenticación ni validaciones para hacer pasar pruebas. No usar base de producción ni tokens reales en pruebas automatizadas.
