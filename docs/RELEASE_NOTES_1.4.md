# EduCore AI 1.4 — Production Foundation

Esta entrega endurece la plataforma para un piloto comercial sin alterar los dominios académicos existentes.

## Incluye

- configuración diferenciada para desarrollo y producción;
- validación obligatoria de secretos y CORS;
- matriz de permisos RBAC reutilizable;
- request ID y medición de latencia;
- logs estructurados;
- health checks de vida y disponibilidad;
- métricas Prometheus básicas;
- imágenes Docker de producción;
- PostgreSQL aislado en red privada;
- CI para backend, frontend y contenedores;
- documentación de despliegue y observabilidad.

## Criterio de aceptación

- 30 pruebas backend aprobadas;
- código Python compilado;
- configuración de producción rechaza secretos débiles;
- `/health/ready` comprueba la conexión a la base de datos.
