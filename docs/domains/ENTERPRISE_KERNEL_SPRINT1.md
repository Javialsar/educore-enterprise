# Enterprise Kernel — Sprint 1

## Límites
El Kernel contiene capacidades transversales y no lógica pedagógica.

## Identity Core
`Organization` representa el cliente legal o grupo educativo. Las instituciones existentes continúan operando como tenants.

## Configuration Core
Las entradas se resuelven por `institution_id + scope + scope_id + key`, se versionan y permiten ocultar secretos en respuestas y auditorías.

## Audit Core
Toda mutación del Kernel genera un registro inmutable con módulo, entidad, acción, usuario, tenant y datos antes/después.

## Principios
- aislamiento multiinstitución;
- compatibilidad evolutiva;
- secretos redactados;
- APIs versionadas;
- trazabilidad desde el inicio.
