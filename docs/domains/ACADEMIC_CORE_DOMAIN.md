# Academic Core Domain (ACD)

## Propósito

Gobernar el tiempo académico institucional: años lectivos, términos/quimestres, parciales, semanas y eventos del calendario. Es la fuente de verdad temporal para matrícula, currículo, planificación, horarios, asistencia, evaluación y promoción.

## Aggregate root

`AcademicYear` es el agregado raíz. Ninguna etapa, semana o evento puede existir fuera de sus fechas.

## Entidades

- `AcademicYear`: año lectivo versionado y ligado a un Country Pack.
- `AcademicStage`: término/quimestre o parcial, con jerarquía padre-hijo.
- `AcademicWeek`: semana numerada e indicador de días pedagógicos.
- `AcademicCalendarEvent`: feriado, suspensión, evaluación, recuperación o evento institucional.
- `AcademicDomainEvent`: bitácora inmutable de eventos del dominio.

## Estados del año lectivo

`draft → active → closed → archived`

También se permite `draft → archived`. Solo puede existir un año activo por institución.

## Invariantes

1. La fecha final siempre es posterior a la inicial.
2. Etapas, semanas y eventos deben quedar dentro del año lectivo.
3. Un parcial debe pertenecer a un término y quedar dentro de sus fechas.
4. No se modifica un año cerrado o archivado.
5. Los números de semana son únicos por año.
6. Toda mutación relevante genera un evento de dominio.
7. Todas las consultas y escrituras están aisladas por `institution_id`.

## APIs

- `POST /api/v1/academic-core/years`
- `GET /api/v1/academic-core/years`
- `POST /api/v1/academic-core/years/{id}/transition`
- `POST /api/v1/academic-core/stages`
- `GET /api/v1/academic-core/stages?academic_year_id=`
- `POST /api/v1/academic-core/weeks`
- `GET /api/v1/academic-core/weeks?academic_year_id=`
- `POST /api/v1/academic-core/calendar-events`
- `GET /api/v1/academic-core/calendar-events?academic_year_id=`
- `GET /api/v1/academic-core/summary`
- `GET /api/v1/academic-core/domain-events`

## Eventos de dominio

- `AcademicYearCreated`
- `AcademicYearActive`
- `AcademicYearClosed`
- `AcademicYearArchived`
- `AcademicStageCreated`
- `AcademicWeekCreated`
- `AcademicCalendarEventCreated`

## Integración

Los siguientes dominios deben referenciar `AcademicYear` o sus etapas, pero no duplicar reglas temporales: Enrollment, Curriculum, Planning, Scheduling, Attendance, Assessment y Promotion.
