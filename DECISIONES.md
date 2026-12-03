# Decisiones del proyecto

## 1. División del trabajo y contrato de comunicación

Decidimos dividir el proyecto en dos componentes: backend, a cargo de Johan Alexis Barrera Vargas, y frontend, a cargo de Cesar Hernan Salas Peñaranda. Ambos componentes se mantienen en un monorepositorio para facilitar su integración y control de versiones. Definimos previamente el contrato `docs/API.md`, estableciendo los endpoints, estructuras JSON, validaciones y permisos, con el propósito de permitir el desarrollo paralelo y reducir problemas de integración.

## 2. Especialización y supervisión de la inteligencia artificial

Organizamos el trabajo del agente mediante seis skills especializadas: `drf-endpoint`, `firebase-security`, `backend-testing`, `code-review`, `render-deployment` y `bruno-testing`. Cada una delimita las instrucciones y responsabilidades de una tarea concreta.

Mediante `AGENTS.md` establecimos un flujo de planificación, aprobación, implementación y verificación. Seleccionamos los modelos y niveles de razonamiento según la complejidad de cada tarea, procurando reducir el consumo innecesario de recursos. Las decisiones técnicas y la aprobación del código permanecen bajo responsabilidad de los integrantes.

## 3. Autenticación y autorización

Decidimos delegar la autenticación a Firebase Authentication mediante Google, evitando almacenar contraseñas de los usuarios de la aplicación o desarrollar un sistema propio de emisión de tokens. El backend verifica los ID tokens mediante Firebase Admin SDK, comprueba su revocación y vincula cada identidad con un usuario de Django utilizando su UID, en lugar de confiar únicamente en su correo electrónico.

Las consultas son públicas, mientras que las escrituras requieren autenticación. El campo `creado_por` se asigna exclusivamente desde el backend y determina quién puede modificar, eliminar o ejecutar acciones sobre cada registro. Así evitamos la suplantación de identidad y la modificación no autorizada de recursos.

## 4. Almacenamiento de secretos y configuración

Separamos la configuración pública de los valores privados:

| Información | Almacenamiento |
| --- | --- |
| SECRET_KEY de Django | Variables privadas de entorno |
| Credenciales y DATABASE_URL de PostgreSQL | Variables privadas de entorno |
| Cuenta de servicio de Firebase Admin | Archivo privado fuera del repositorio y variable de entorno en el backend |
| ID tokens de usuarios | Gestionados por Firebase y utilizados durante la sesión; nunca versionados |
| Configuración pública de Firebase Web | Variables del frontend |
| URLs públicas y orígenes autorizados | Configuración de entorno y documentación |

En desarrollo utilizamos archivos `.env` ignorados por Git y variables de entorno del sistema. En producción utilizaremos las variables privadas de Render y la configuración pública correspondiente en Vercel. Los archivos `.env.example` únicamente contienen plantillas sin secretos.

Esta separación permite mantener un repositorio público sin comprometer credenciales, facilita el cambio entre ambientes y permite rotar claves sin modificar el código. También configuramos cookies seguras, HTTPS, HSTS, orígenes CORS específicos y acceso interno a PostgreSQL en producción.

## 5. Auditoría y corrección del código generado

Decidimos validar independientemente el código producido por la IA mediante pruebas automatizadas, auditorías y comprobaciones manuales. La auditoría inicial identificó nueve hallazgos relacionados con cookies inseguras, exclusión insuficiente de credenciales, condiciones de carrera, documentación y preparación del despliegue.

Corregimos las escrituras concurrentes que podían restaurar citas canceladas o provocar errores internos, reforzamos la configuración de seguridad y ampliamos las exclusiones de Git. Incorporamos 20 pruebas adicionales, alcanzando 105 pruebas automatizadas aprobadas en PostgreSQL.

Finalmente, verificamos localmente la autenticación con dos cuentas reales de Google y las respuestas HTTP 200, 201, 401 y 403. Adoptamos esta metodología porque una implementación generada por IA no debe considerarse correcta sin evidencias de su funcionamiento.