# Despliegue de producción

## Requisitos

- Docker Engine 26+ y Docker Compose v2.
- Dominio con HTTPS mediante proxy inverso o balanceador.
- Copias de seguridad cifradas para PostgreSQL.
- Secretos administrados fuera del repositorio.

## Arranque

```bash
cp .env.production.example .env.production
# Edite todas las credenciales y dominios.
docker compose --env-file .env.production -f docker-compose.production.yml up -d --build
```

La aplicación queda disponible en el puerto definido por `HTTP_PORT`.

## Comprobaciones

```bash
curl http://localhost:8080/health/live
curl http://localhost:8080/health/ready
```

## Controles obligatorios antes del piloto

1. Reemplazar `SECRET_KEY` por un valor aleatorio de 32 o más caracteres.
2. Restringir `CORS_ORIGINS` al dominio institucional.
3. Deshabilitar `/docs` en producción salvo necesidad operativa.
4. Programar respaldos diarios y verificar restauración.
5. Terminar TLS en un proxy administrado.
6. Mantener PostgreSQL sin exposición pública.
