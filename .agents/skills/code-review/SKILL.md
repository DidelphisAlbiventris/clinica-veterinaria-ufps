---
name: code-review
description: >-
  Revisar cambios de Git del backend, detectar errores de seguridad, regresiones, incumplimientos de requisitos y problemas antes de un commit o pull request.
---

# code-review
## Procedimiento
1. Ejecutar git status y revisar git diff, git diff --cached y archivos nuevos relevantes. Limitarse a cambios del encargo.
2. Comparar contra AGENTS.md, requisitos pertinentes y contrato de API. Comprobar migraciones, restricciones, errores asociados a campos, estados HTTP y compatibilidad con frontend.
3. Priorizar autenticación verificada, permisos por objeto, creado_por inmutable, borrados indirectos, condiciones de concurrencia y secretos. No mostrar valores sensibles al reportar hallazgos.
4. Comprobar que no se incluyeron .env reales, credenciales, tokens, archivos generados innecesarios o cambios ajenos a la tarea. Revisar tanto cambios preparados como no preparados.
5. Ejecutar pruebas relacionadas y reportar resultados reales, sin afirmar que pasaron pruebas no ejecutadas.
6. Reportar hallazgos de mayor a menor gravedad con archivo/línea, impacto y corrección sugerida. Si no hay hallazgos, indicar cobertura y riesgos pendientes. Sugerir mensaje de commit si se solicita.

## Límites
Revisión de solo lectura: no editar archivos, instalar dependencias, hacer commit, push o merge sin una autorización posterior.
