# Colección Bruno — Clínica Veterinaria

Colección en `clinica-veterinaria/`. Contrato: `../docs/API.md`. Existen capturas de la secuencia 401, 201 y 403 en Render; no acreditan la ejecución de toda la colección.

## Apertura y entornos

1. Abrir Bruno y seleccionar **Open Collection** sobre esta carpeta. Si Bruno no está instalado, instalar la aplicación desde su distribuidor oficial; no se añade dependencia al proyecto.
2. Elegir **Local** (`http://127.0.0.1:8000`) o **Produccion** (`https://clinica-veterinaria-api-bn5b.onrender.com`). La URL no lleva `/api/` final.
3. La colección no tiene autenticación compartida. Cada petición protegida incluye su propio Bearer; las pruebas sin token usan `auth: none` y carecen de Authorization. Comprobar en la interfaz de Bruno los encabezados efectivos antes de enviarlas.
4. **No ejecutar toda la colección con Runner.** Las carpetas de escrituras, carga, seguridad y eliminaciones son de ejecución individual y ordenada. En Produccion las peticiones POST/PUT/PATCH/DELETE se bloquean salvo que se cambie manualmente `habilitar_escrituras_render` a `SI_MANUAL`; revertirlo a `NO` inmediatamente después. Esta habilitación futura requiere autorización separada.

## Tokens

Iniciar sesión con dos cuentas Google diferentes en el mismo proyecto Firebase que utiliza el backend. Puede emplearse la página local externa `C:\Users\Johan\pruebas-firebase\pruebas-firebase.html` si se confirma que obtiene el **ID token** con `getIdToken()`, sin registrar ni persistir tokens. No se incorpora la página a esta colección.

En la pestaña **Secrets** de cada entorno Bruno, configurar `token_usuario_a` y `token_usuario_b` como variables secretas locales. Nunca pegarlos en archivos, consola, chat, capturas, exportaciones o reportes. No utilizar credenciales Firebase Admin. Si caducan, obtener nuevos ID tokens y sustituir solo sus valores secretos locales. No usar el CLI con tokens en argumentos: podrían quedar en el historial de shell o la lista de procesos.

## Datos y variables

Ejecutar `02-autenticacion/yo-usuario-a.bru` y `yo-usuario-b.bru`: guardan `id_usuario_a` e `id_usuario_b`. Comprobar que son diferentes.

Antes de crear citas, definir manualmente `fecha_cita_1` a `fecha_cita_5` como fechas/hora ISO 8601 futuras con desplazamiento `-05:00`, separadas entre sí, por ejemplo un día distinto por cita y margen de varios días respecto a la ejecución. Para `06-eliminaciones/crear-cita.bru`, definir también `fecha_cita_desechable` con el mismo formato, futura y distinta de las cinco fechas definitivas. Definir `fecha_inicio` y `fecha_fin` en formato `YYYY-MM-DD` para la consulta de rango. Los IDs de recursos se guardan en el entorno tras respuestas 201.

La carga definitiva propuesta son cinco propietarios con documentos `{{marcador}}-P1` a `P5`, cinco mascotas relacionadas y cinco citas. Ejecutar primero propietarios 1–5, después mascotas 1–5 y citas 1–4. **La quinta cita corresponde exclusivamente a `05-seguridad/evidencia-02-creador.bru`.**

Antes de repetir cualquier POST, buscar el marcador en las lecturas, recorrer todas las páginas y verificar coincidencia exacta, creador y relaciones. Si ya existe, registrar/reutilizar su ID en el entorno y omitir el POST. Si hay ambigüedad, detenerse; la API no dispone de creación idempotente. No reenviar a ciegas un POST que agotó el tiempo de espera: buscar primero el recurso. No alterar ni eliminar registros ajenos.

Los archivos de entorno versionados no conservan IDs ni fechas de ejecuciones anteriores. Antes de reanudar pruebas sobre registros existentes, recuperar sus IDs mediante lecturas autenticadas de su creador y verificar marcador, relaciones y creador; no repetir la carga por el solo hecho de que falten variables locales.

## Orden de pruebas

1. Ejecutar yo-usuario-a y yo-usuario-b para registrar IDs Django. Las lecturas veterinarias y /api/ llevan Bearer A (200); sin token esperan 401. Swagger/OpenAPI permanecen públicos.
2. Comprobar `yo-sin-token` (401) y que los IDs Django de A/B sean distintos; las pruebas sin token no deben heredar Authorization.
3. En Local, hacer la carga ficticia según la secuencia anterior. En Produccion, esperar autorización explícita para cualquier escritura.
4. Ejecutar PUT y PATCH por separado para cada modelo; comprobar 200 y el cuerpo. Las validaciones de la carpeta seguridad esperan 400; las modificaciones/cancelaciones ajenas, 403. Ejecutar cancelación propia de la cita 4 una vez (200), y solo después la repetida (400).
5. Ejecutar los cuatro archivos de evidencia en orden: POST sin token (401), mismo POST con A (201), PATCH con B (403), PATCH con A (200). Antes de cada petición verificar que el cuerpo, la mascota, la fecha y el entorno son los previstos. Tras el 403, consultar el detalle y comprobar que el motivo sigue intacto.
6. Para DELETE, crear **registros desechables independientes** con los tres archivos `06-eliminaciones/crear-*.bru`. Ejecutar `citas-desechable.bru`, `mascotas-desechable.bru` y `propietarios-desechable.bru`, en ese orden. Confirmar visualmente sus IDs y creador antes del borrado; no usar IDs de los cinco definitivos.

Las respuestas esperadas son 200 en lecturas propias autenticadas, actualizaciones y cancelación propia; 201 en creaciones; 204 sin JSON en DELETE; 400 para validaciones; 401 sin token o con token alterado; 403 en escrituras ajenas y 404 en lecturas de detalle ajenas o inexistentes. La estructura paginada es `count/next/previous/results`, con máximo diez elementos por página.

## Paginación real, solo Local

Usar exclusivamente `07-paginacion-local/`, cuyo POST/DELETE rechaza cualquier URL distinta de Local. Configurar `indice_temporal` sucesivamente de 1 a 11 y ejecutar `01-crear-temporal.bru` una vez por índice, **solo tras comprobar que no existe su documento exacto**. Guardar los IDs generados. Ejecutar páginas 1 y 2: se espera `count >= 11`, diez elementos en la primera y al menos uno en la segunda. Para limpiar, asignar a `id_temporal_eliminar` cada uno de esos once IDs y ejecutar `04-eliminar-temporal.bru` individualmente tras confirmar que corresponde al documento temporal y al creador A. Si alguna petición falla, no continuar con borrados por suposición.

## Evidencias Render

Ya existen `evidencias/01-sin-token-401.png`, `02-con-token-201.png` y `03-otro-usuario-403.png`. Muestran método, URL HTTPS de Render y código de respuesta; no equivalen a una prueba de toda la colección. La primera y segunda captura usan el mismo POST; la tercera muestra la ruta de la quinta cita. La captura complementaria del PATCH propio 200 está pendiente. Antes de publicar las imágenes, revisar y ocultar cualquier dato personal visible sin alterar el método, la URL ni el resultado. No generar capturas simuladas.

Para cualquier nueva escritura en Render se requiere autorización: seleccionar Produccion, revisar URL/método/cuerpo y habilitar temporalmente `SI_MANUAL`; revertirlo a `NO` al terminar. Ocultar la pestaña de autenticación y cualquier encabezado que revele tokens.

## Errores y protección

Un 401 con token real puede indicar caducidad: renovarlo mediante Firebase y actualizar solo el secreto local. Un 403 exige comprobar que las cuentas A y B son distintas y que el recurso pertenece a A. Un 400 exige revisar campos y fecha futura; no cambiar el backend para adaptar la prueba. Un 503 indica indisponibilidad de autenticación. Revisar antes de versionar `git status`, cambios preparados y no preparados, y exportaciones/archivos temporales; no incluir valores de secretos. Las variables de ID no son secretas, pero pueden ensuciar los archivos de entorno: restaurar los valores temporales antes de preparar un commit.

## Contrato privado: carpeta 08-aislamiento

La política original permitía lecturas públicas; las capturas existentes se conservan como evidencias históricas. La carpeta nueva no fue ejecutada contra Render. Los GET usan A o B según el caso; ejecutar primero /api/yo/ de ambas cuentas para id_usuario_a/id_usuario_b. Las listas deben contener únicamente creado_por igual al ID Django correspondiente. La paginación cuenta solo registros propios.

Las pruebas de relación ajena POST usan B con IDs existentes de A. Para PATCH configurar localmente id_prop_b e id_pet_b con registros realmente creados por B; no guardar tokens en estos archivos. fecha_cita_1 debe ser futura. Los registros válidos de carga/escritura y sus relaciones deben pertenecer a A; si hay históricos cruzados, diagnosticarlos sin reasignar autorías. Las nuevas escrituras negativas están bloqueadas fuera de Local. Un fallo de aislamiento podría crear/modificar datos: no ejecutar estas pruebas en producción automáticamente.

Tras 403 o 400, verificar con el creador que el objeto no cambió. No consultar con B para comprobar un objeto A: ahora devolvería 404. No recuperar el stash como parte de esta adaptación; su reconciliación permanece pendiente y explícita.
