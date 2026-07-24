# Teacher Assignment & Workload Domain

## Propósito
Administrar el distributivo docente, la carga pedagógica y las actividades no lectivas por año lectivo, institución, paralelo y asignatura.

## Agregados
- `WorkloadPolicy`: límites normativos por Country Pack.
- `TeacherAssignment`: asignación pedagógica docente–paralelo–asignatura.
- `TeacherDuty`: tutorías, comisiones y carga administrativa.

## Invariantes
- El paralelo pertenece al año lectivo seleccionado.
- Docente, paralelo y asignatura pertenecen a la misma institución.
- La carga pedagógica no supera `max_teaching_hours`.
- La carga total no supera `max_weekly_hours`.
- No se duplica una asignación docente–paralelo–asignatura.

## Integración futura
El Scheduling Engine consumirá estas asignaciones y la política `max_consecutive_teaching_hours` para generar horarios sin conflictos.
