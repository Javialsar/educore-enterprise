# ADR 0010: Promotion decisions are Country Pack driven

## Decisión
Las reglas de promoción no se codifican como constantes globales. Se encapsulan en `ProgressionPolicy` por año lectivo y Country Pack.

## Consecuencia
EduCore AI puede adaptar aprobación, recuperación, asistencia mínima y número de asignaturas reprobadas sin modificar el núcleo.
