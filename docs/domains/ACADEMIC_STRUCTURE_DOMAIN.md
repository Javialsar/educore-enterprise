# Academic Structure Domain

Define la estructura académica reutilizable de cada institución: sedes, jornadas, niveles, subniveles, grados, espacios y paralelos.

## Invariantes
- Todos los objetos pertenecen a una institución.
- Un código es único dentro de su ámbito.
- Un paralelo pertenece a un año lectivo, grado, sede y jornada.
- La capacidad del paralelo no puede superar la del espacio asignado.
- Un espacio debe pertenecer a la misma sede del paralelo.
- Los años archivados no admiten nuevos paralelos.

## Integraciones
El dominio consume `AcademicYear` del ACD y será consumido por matrícula, horarios, carga docente, asistencia y evaluación.
