# Observabilidad

EduCore AI incorpora:

- `X-Request-ID` en cada respuesta.
- `X-Process-Time-Ms` para latencia.
- logs JSON por solicitud.
- `/health/live` para vida del proceso.
- `/health/ready` para disponibilidad de base de datos.
- `/metrics` en formato Prometheus básico.

Para un piloto se recomienda recolectar logs con Loki/OpenSearch y métricas con Prometheus/Grafana.
