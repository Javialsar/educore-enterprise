# EduCore AI 0.6.0 — Academic Operations Foundation

## Entregado
- Períodos académicos y estado de ciclo de vida.
- Cursos, paralelos, jornada, nivel, capacidad y tutor.
- Expediente estudiantil con necesidades de apoyo educativo.
- Importación de estudiantes CSV/XLSX.
- Matrículas con control de capacidad.
- Sesiones y registros de asistencia.
- Categorías y entradas iniciales de calificación.
- Panel académico integrado al frontend.
- Seguridad sin dependencias criptográficas externas: PBKDF2-HMAC-SHA256 y tokens HS256.
- Aislamiento institucional aplicado a todas las rutas académicas.

## Calidad
- 12 pruebas backend aprobadas.
- Validación Python completa.
- La compilación frontend requiere ejecutar `npm ci`; las dependencias no estaban disponibles en el entorno de empaquetado.
