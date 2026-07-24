# Attendance Engine Domain

Fuente oficial de asistencia por clase programada. El dominio vincula matrícula por paralelo, horario publicado, docente, asignatura, bloque y estudiante.

## Capacidades
- matrícula formal por paralelo;
- apertura de sesiones desde clases publicadas;
- asistencia masiva y control de nómina;
- cierre inmutable de sesión;
- atrasos y justificaciones;
- alertas por bajo porcentaje;
- reportes XLSX y PDF.

## Invariantes
1. Solo se abre asistencia desde un horario publicado.
2. Solo estudiantes matriculados en el paralelo pueden registrarse.
3. Una sesión debe contener toda la nómina antes de cerrarse.
4. Una sesión cerrada no admite cambios.
5. Una justificación aprobada convierte la ausencia en justificada.
