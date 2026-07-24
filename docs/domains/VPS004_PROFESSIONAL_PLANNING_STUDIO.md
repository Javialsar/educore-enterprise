# VPS-004 — Professional Planning Studio MVP

El Professional Planning Studio unifica el ciclo docente de planificación: workspace persistente, autoguardado optimista, calidad pedagógica, recomendaciones, versiones, timeline, workflow y exportación.

## Principios

- Una planificación constituye la única fuente de verdad.
- El workspace conserva estado de interfaz sin duplicar el documento.
- Cada autoguardado incrementa una secuencia para detectar edición concurrente.
- Las recomendaciones pueden aceptarse o descartarse y quedan auditadas en el timeline.
- Solo borradores o planificaciones en revisión pueden editarse.
- La calidad mínima para enviar a revisión es 70.

## Endpoints

- `POST /api/v1/planning-studio/workspaces`
- `GET /api/v1/planning-studio/plannings/{planning_id}`
- `PATCH /api/v1/planning-studio/plannings/{planning_id}/autosave`
- `POST /api/v1/planning-studio/plannings/{planning_id}/recommendations/generate`
- `POST /api/v1/planning-studio/recommendations/{recommendation_id}/action`
- `POST /api/v1/planning-studio/plannings/{planning_id}/versions/{version_id}/restore`
- `POST /api/v1/planning-studio/plannings/{planning_id}/submit`
