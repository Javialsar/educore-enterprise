# ADR-0007: El horario es un resultado versionado

## Decisión
El horario no sobrescribe sesiones vigentes. Cada generación crea una `ScheduleVersion`; una sola versión puede publicarse por año lectivo.

## Consecuencia
Se preservan simulaciones, auditoría y capacidad de volver a una versión anterior.
