# VPS-003 — Enterprise User & Access Management

## Alcance

Gestión institucional de usuarios con invitaciones seguras, perfiles ampliados, control de estado, revocación de sesiones, asignación a sedes e importación CSV.

## Seguridad

- Las invitaciones almacenan únicamente SHA-256 del token.
- Los administradores no pueden bloquear su propia cuenta.
- Bloquear un usuario revoca todas sus sesiones activas.
- Todas las consultas y mutaciones se restringen por `institution_id`.
- El token de invitación se devuelve solo como `development_token` para pruebas locales; en producción debe enviarse por Notification Core.

## CSV de importación

Columnas: `full_name,email,role,password`. `role` admite `admin`, `rector`, `coordinator` y `teacher`.
