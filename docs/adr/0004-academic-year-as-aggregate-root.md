# ADR-0004: AcademicYear como agregado raíz

- Estado: Aceptada
- Fecha: 2026-07-21

## Contexto

Matrícula, planificación, horarios, asistencia, evaluación y promoción necesitan una única fuente temporal. El modelo previo `AcademicPeriod` era demasiado plano para representar años, quimestres/términos, parciales, semanas y excepciones de calendario.

## Decisión

Crear `AcademicYear` como agregado raíz del Academic Core Domain. `AcademicStage`, `AcademicWeek` y `AcademicCalendarEvent` dependen de este agregado y deben respetar sus límites temporales. Solo se permite un año activo por institución.

## Consecuencias

- Se elimina la duplicación de reglas temporales en otros dominios.
- Country Packs podrán definir estructuras diferentes sin modificar el núcleo.
- Los dominios existentes migrarán progresivamente de `AcademicPeriod` al nuevo agregado.
- Se conserva temporalmente `AcademicPeriod` por compatibilidad con la versión 0.6.
