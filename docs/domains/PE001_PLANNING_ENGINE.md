# PE-001 — Planning Engine

## Propósito
Centraliza reglas de negocio, validación, calidad, recomendaciones y eventos del ciclo de planificación.

## Dimensiones de calidad
Currículo 20 %, objetivos 15 %, metodología 15 %, DUA 15 %, evaluación 20 %, recursos 10 % y redacción 5 %.

## Endpoints
- `POST /api/v1/planning-engine/plannings/{id}/validate`
- `GET /api/v1/planning-engine/plannings/{id}/report`
- `POST /api/v1/planning-engine/plannings/{id}/recommendations`
- `GET /api/v1/planning-engine/plannings/{id}/events`

## Persistencia
`planning_validation_runs` conserva el resultado de cada validación. `planning_domain_events` mantiene eventos ordenados por versión del agregado.
