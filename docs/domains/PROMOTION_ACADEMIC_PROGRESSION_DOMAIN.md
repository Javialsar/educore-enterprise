# Promotion & Academic Progression Domain

## Propósito
Consolidar resultados académicos y asistencia para emitir decisiones auditables de promoción, recuperación, supletorio, retención o graduación.

## Agregado principal
`AcademicProgressionRecord`, delimitado por institución, año lectivo, estudiante y paralelo.

## Entradas
- Libro de calificaciones.
- Matrícula oficial por paralelo.
- Asistencia desde horario publicado.
- Política de promoción del Country Pack.

## Estados
`draft → calculated → approved → published → archived`.

## Invariantes
- Una sola política por institución y año lectivo.
- La nota de recuperación no supera la nota mínima de aprobación.
- Una sola decisión por estudiante, paralelo y año.
- Solo una decisión aprobada puede publicarse.
- La publicación genera historial académico inmutable.
