# Arquitectura EduCore AI 0.5

## Capas
- React + TypeScript para la experiencia institucional.
- FastAPI para APIs REST y documentación OpenAPI.
- SQLAlchemy para persistencia multiinstitución.
- PostgreSQL en producción y SQLite para desarrollo/pruebas.
- JWT y roles para seguridad.
- Servicios de exportación DOCX/PDF.
- Importadores CSV/XLSX para currículo y docentes.

## Dominios implementados
1. Identidad y acceso.
2. Instituciones y plantillas.
3. Docentes y usuarios.
4. Catálogo curricular versionado.
5. Relaciones destreza-indicador.
6. Planificación microcurricular.
7. Flujo de revisión y aprobación.
8. Exportación documental.

## Aislamiento
Las consultas de usuarios, docentes y planificaciones se limitan a la institución autenticada. El currículo constituye un catálogo de conocimiento compartido y versionado.

## Próximos dominios
- Cursos, paralelos y nóminas.
- Asistencia y calificaciones.
- Distributivo docente y horarios.
- Adaptaciones curriculares individualizadas.
- Importación de plantillas Word institucionales.
