# Changelog

## [2.2.0] - 2026-07-23

### Added
- VPS-002 Enterprise Institution Management.
- Organizaciones, instituciones, responsables y sedes administrables.
- Ciclo de vida institucional, permisos y auditoría.
- Interfaz administrativa y 56 pruebas backend aprobadas.

## [1.9.0] - 2026-07-23

### Added
- Enterprise Kernel Sprint 1: Organization, Configuration, Session y Audit cores.
- APIs y migración del Kernel.
- Pruebas de límites multiinstitución y redacción de secretos.

## [1.6.0] - 2026-07-22
### Added
- Biblioteca de plantillas DOCX institucionales.
- Marcadores, mapeo, firmas y exportación sobre formatos reales.

# 1.2.0 - Gradebook & Assessment Engine

- Weighted gradebook categories and activities.
- Bulk score entry, recovery tracking and normalized averages.
- Low-performance alerts and XLSX/PDF exports.

# Changelog

## [1.5.0] - 2026-07-22
### Added
- Editor profesional de planificaciones.
- Versionado, comentarios, instrumentos y calidad pedagógica.

## [1.0.0] - 2026-07-21
- Scheduling Domain: bloques, disponibilidad, generación, versionado y publicación.

### Added
- Teacher Assignment & Workload Domain.
- Subjects, workload policies, teaching assignments and non-teaching duties.
- Workload limit validation and scheduling-ready contracts.

## [0.8.0] - 2026-07-21
### Added
- Academic Structure Domain.
- Campuses, shifts, levels, grades, spaces and class sections.
- Capacity and tenant isolation rules.

## [0.7.0-acd] - 2026-07-21

### Added
- Academic Core Domain: años lectivos, etapas, semanas, calendario y eventos de dominio.
- APIs y reglas de transición del núcleo académico.
- Documento de arquitectura ACD y pruebas básicas.

# Changelog

## [1.5.0] - 2026-07-22
### Added
- Editor profesional de planificaciones.
- Versionado, comentarios, instrumentos y calidad pedagógica.

All notable changes to EduCore AI are documented here.

The project follows [Semantic Versioning](https://semver.org/).

## [0.5.0] - 2026-07-21

### Added
- Professional monorepository baseline.
- Multi-institution authentication and role management.
- Versioned curriculum catalog with CSV/XLSX import.
- Formal skill-to-indicator relationships.
- ERCA and ACC planning generation with DUA support.
- Institutional planning workflow and audit trail.
- Word and PDF exports.
- GitHub issue, pull request, security, and CI governance.

## [0.6.0] - 2026-07-21
### Added
- Academic periods, course groups, students, enrollments, attendance and grade foundation.
- Student CSV/XLSX import and academic dashboard.
- Institutional isolation tests for academic entities.
### Changed
- Replaced external password/JWT runtime dependencies with audited standard-library primitives.

## [1.1.0] - 2026-07-21
### Added
- Attendance Engine Domain conectado al horario publicado.
- Matrícula formal por paralelo.
- Sesiones, registros, justificaciones y alertas.
- Exportación XLSX y PDF.

## [1.3.0] - 2026-07-21
### Added
- Promotion & Academic Progression Engine.
- Country Pack progression policies.
- Academic history and XLSX/PDF promotion reports.

## [1.4.0] - 2026-07-22

### Added
- Configuración segura diferenciada por ambiente.
- Matriz reutilizable de permisos RBAC.
- Identificador y tiempo de procesamiento por solicitud.
- Logs estructurados, métricas y health checks.
- Dockerfiles de producción y red privada para PostgreSQL.
- Pipeline CI con pruebas, compilación y construcción de contenedores.
- Guías de despliegue y observabilidad.

## 1.7.0
- Advanced institutional workflow with review rounds, SLA, observations and sequential approvals.

## [1.8.0] - 2026-07-22
### Added
- EAIOS Foundation with tenant-isolated agent and tool registries.
- Audited AI sessions and executions.
- Deterministic Planning Agent EA-002.
- Provider contract prepared for external AI gateways.

## [2.0.0] - 2026-07-23

### Added
- Enterprise Cognitive Runtime with context builder, prompt compiler, skill registry, quality validation and explainable execution trace.
- Planning Agent 2.0 skills for objectives, DUA and assessment.
- Runtime capabilities and execution APIs.

## 2.1.0
- VPS-001 Enterprise Authentication Slice.
- Refresh tokens rotativos y sesiones revocables.
- Recuperación y restablecimiento de contraseña.
- Auditoría de autenticación y cierre de sesión desde la interfaz.

## 2.3.0
- VPS-003 Enterprise User & Access Management.

## 2.4.0
- Añade VPS-004 Professional Planning Studio MVP.
- Incorpora workspaces, autoguardado, recomendaciones, timeline y restauración de versiones.
- Integra envío a revisión y calidad pedagógica desde el Studio.

## 2.5.0 — PE-001 Planning Engine
- Motor de reglas y validación persistida.
- Calidad multidimensional ponderada.
- Recomendaciones estructuradas del dominio.
- Eventos de planificación con versión de agregado.
- APIs de reporte, validación, recomendaciones y eventos.

## 2.6.0 — PE-002 Planning Lifecycle

- Added centralized planning state machine and lifecycle authorization.
- Locked editing outside draft status across API and Planning Studio.
- Added validation-gated submission, approval, publication, archive and restore operations.
- Added lifecycle timestamps, lock metadata and versioned transitions.
- Added lifecycle APIs, domain events, documentation and automated tests.
