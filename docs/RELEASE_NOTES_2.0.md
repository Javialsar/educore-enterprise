# EduCore AI 2.0 — Enterprise Cognitive Runtime

## Alcance

Esta versión convierte la base EAIOS en un runtime cognitivo ejecutable y extensible.

## Capacidades

- Context Builder multiinstitución.
- Prompt Compiler determinístico, versionado y con huella SHA-256.
- Skill Registry reutilizable.
- Planning Agent 2.0 compuesto por skills.
- Model Gateway desacoplado mediante el registro de proveedores.
- Quality Validator con umbral configurable.
- Trace explicable por ejecución.
- Auditoría integrada con el Enterprise Kernel.

## Skills oficiales iniciales

- `objective.generate`
- `dua.generate`
- `assessment.generate`

## API

- `GET /api/v1/eaios/runtime/capabilities`
- `POST /api/v1/eaios/runtime/execute`

## Compatibilidad

No elimina los endpoints de EAIOS 1.8. El nuevo runtime convive con la ejecución simple para facilitar migración gradual.
