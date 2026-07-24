# VPS-002 — Enterprise Institution Management

EduCore AI 2.2 incorpora la administración empresarial de organizaciones educativas, instituciones, responsables y sedes.

## Capacidades

- Relación opcional entre organización e institución.
- Identidad legal, código, ubicación, contacto, branding y configuración regional.
- Estados `active`, `suspended` y `archived`.
- Responsables institucionales, incluido un contacto principal.
- Gestión de sedes con código único por institución.
- Permisos específicos para organizaciones e instituciones.
- Auditoría de creación, actualización, cambio de estado, responsables y sedes.

## Endpoints

- `GET /api/v1/institution-management/organizations`
- `PATCH /api/v1/institution-management/organizations/{id}`
- `POST /api/v1/institution-management/institutions`
- `GET /api/v1/institution-management/institutions`
- `GET /api/v1/institution-management/institutions/{id}`
- `PATCH /api/v1/institution-management/institutions/{id}`
- `POST /api/v1/institution-management/institutions/{id}/status`
- `POST /api/v1/institution-management/institutions/{id}/contacts`
- `GET /api/v1/institution-management/institutions/{id}/contacts`
- `POST /api/v1/institution-management/institutions/{id}/campuses`
- `GET /api/v1/institution-management/institutions/{id}/campuses`
- `PATCH /api/v1/institution-management/campuses/{id}`
- `GET /api/v1/institution-management/summary`
