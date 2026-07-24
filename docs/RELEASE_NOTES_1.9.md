# EduCore AI 1.9 — Enterprise Kernel Sprint 1

Primera implementación ejecutable del Kernel compartido.

## Incluye
- Identity Core evolutivo con organizaciones empresariales.
- Configuration Core jerárquico y versionado.
- Audit Core multiinstitución con estado anterior/posterior.
- Modelo de sesiones preparado para refresh tokens y revocación.
- APIs `/api/v1/kernel/*`.
- Migración `0013_enterprise_kernel_sprint1.sql`.

## Compatibilidad
La entrega mantiene las tablas y contratos anteriores. Las nuevas capacidades se agregan sin exigir una migración inmediata de todos los dominios al Kernel.
