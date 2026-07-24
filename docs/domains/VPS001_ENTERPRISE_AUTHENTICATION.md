# VPS-001 — Enterprise Authentication Slice

Vertical slice de autenticación de EduCore AI 2.1. Incluye access tokens, refresh tokens rotativos, sesiones revocables, recuperación de contraseña, auditoría y compatibilidad con tokens heredados.

## Seguridad
- Access token de corta duración.
- Refresh token de 30 días almacenado únicamente como huella SHA-256.
- Rotación obligatoria del refresh token.
- Revocación de todas las sesiones después de restablecer la contraseña.
- Aislamiento por institución.
- Auditoría de inicio, cierre y recuperación.

## Endpoints
`POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/sessions`, `POST /auth/forgot-password`, `POST /auth/reset-password`, `GET /auth/me`.

En producción, el token de recuperación debe entregarse mediante Notification Core; la respuesta directa se mantiene únicamente para desarrollo y pruebas.
