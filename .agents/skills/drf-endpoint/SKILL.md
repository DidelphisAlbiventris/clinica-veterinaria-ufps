---
name: drf-endpoint
description: >-
  Implementar o modificar modelos, migraciones, serializadores, validaciones, ViewSets, filtros, paginación, acciones y documentación OpenAPI de la clínica veterinaria.
---

# drf-endpoint
## Procedimiento
1. Leer AGENTS.md y solo las secciones pertinentes de docs/REQUISITOS.md y docs/API.md, si existe. Si una decisión no está definida, señalarla en el plan.
2. Identificar los archivos afectados en backend/veterinaria/ y config/. Presentar un plan antes de editar.
3. Respetar campos, choices, relaciones, related_name y restricciones del dominio. Mantener las migraciones existentes; no borrar datos.
4. Usar ModelSerializer con fields explícitos, source cuando corresponda, y errores 400 en español asociados al campo. En PUT/PATCH combinar valores entrantes con los existentes para validar invariantes.
5. Usar ModelViewSet, DefaultRouter, django-filter y paginación global según requisitos. Mantener creado_por y estado como campos de solo lectura; asignar creado_por desde request.user.
6. Para acciones de detalle usar self.get_object() y comprobar permisos antes de escribir. Historial exige mascota propia y devuelve solo citas propias; cancelación solo desde programada. Relaciones de entrada propias, también la relación efectiva omitida en PATCH. Referencias históricas ajenas: ID/nombre null solo en respuestas. Documentar la forma de respuesta acordada.
7. Proteger la unicidad de citas programadas con restricciones de base de datos y manejar conflictos esperados sin devolver 500. Evitar borrados en cascada que afecten registros ajenos.
8. Agregar o actualizar pruebas y contrato de API si corresponde. Ejecutar manage.py check y las pruebas relacionadas desde backend/.

## Límites
No modificar frontend/, instalar dependencias ni ampliar el alcance sin aprobación. No introducir reglas de negocio que no estén acordadas.
