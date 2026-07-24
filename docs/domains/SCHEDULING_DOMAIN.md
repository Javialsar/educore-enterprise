# Scheduling Domain

El dominio transforma el distributivo docente en sesiones calendarizadas sin modificar las reglas laborales del dominio de carga.

## Agregados
- `ScheduleVersion`: agregado raíz versionado y publicable.
- `TimeBlock`: unidad temporal institucional.
- `TeacherAvailability`: restricción dura o preferencia.
- `ScheduledLesson`: resultado de asignar docente, paralelo, asignatura, bloque y espacio.

## Invariantes
- Un docente, paralelo o aula no puede ocupar el mismo bloque dos veces en una versión.
- Los bloques pertenecen a un año lectivo y jornada de la institución.
- Las indisponibilidades docentes son restricciones duras.
- Solo una versión publicada permanece vigente por año lectivo.
- Las horas no asignadas se registran como conflictos pendientes.

## Generador inicial
`greedy-v1` aplica un algoritmo determinista con control de cruces, disponibilidad, aulas y distribución semanal. Es una base reemplazable por un solver de restricciones en versiones posteriores.
