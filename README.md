# EduCore AI - Piloto Institucional 0.5

> Versión actual: **1.3.0 — Gradebook & Assessment Engine**

Plataforma multiinstitución para gestión curricular y elaboración de planificaciones microcurriculares con ERCA/ACC, enfoque DUA, flujo de aprobación y exportación Word/PDF.

## Ejecutar
```bash
docker compose up --build
```

- Web: http://localhost:5173
- API: http://localhost:8000
- OpenAPI: http://localhost:8000/docs

## Primer acceso
Use **Inicializar** para crear la institución y la cuenta administradora.

## Importación curricular
El panel **Currículo** acepta archivos `.csv` y `.xlsx`. Las columnas mínimas son `codigo`, `texto` y `tipo`. Para vincular una destreza con su indicador, agregue `codigo_indicador` en la fila de la destreza.

## Importación de docentes
El panel **Docentes** acepta `.csv` y `.xlsx` con las columnas `nombre`, `correo` y opcionalmente `especialidad`.

## Pruebas
```bash
cd backend
PYTHONPATH=. pytest -q
```


## Academic Core Domain 0.8

Consulte `docs/domains/ACADEMIC_CORE_DOMAIN.md` para el modelo temporal académico, APIs, reglas y eventos.


## Promotion & Academic Progression Engine 1.3
Políticas por Country Pack, consolidación de notas y asistencia, decisiones, historial y actas.

## Ejecución de producción (v1.5)

```bash
cp .env.production.example .env.production
# Configure secretos y dominio institucional.
docker compose --env-file .env.production -f docker-compose.production.yml up -d --build
```

Comprobaciones operativas:

```text
GET /health/live
GET /health/ready
GET /metrics
```

Consulte `docs/operations/PRODUCTION_DEPLOYMENT.md` antes de instalar el piloto.


## Editor Profesional de Planificaciones

La versión 1.5 incorpora versionado automático, observaciones colaborativas, rúbricas estructuradas y diagnóstico de calidad pedagógica. Abra **Planificaciones** y seleccione **Editor Pro**.


## Plantillas institucionales avanzadas
Cargue archivos DOCX con marcadores como `{{institution_name}}`, `{{teacher_name}}`, `{{skill}}`, `{{indicator}}`, `{{strategies}}`, `{{resources}}` y `{{assessment}}`.
