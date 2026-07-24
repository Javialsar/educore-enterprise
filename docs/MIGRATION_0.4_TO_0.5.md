# Migración 0.4 a 0.5

La versión 0.5 incorpora nuevas tablas y columnas. Para una instalación piloto sin datos productivos, el procedimiento recomendado es:

```bash
docker compose down -v
docker compose up --build
```

Esto recrea PostgreSQL con el esquema 0.5. Antes de utilizar datos reales se incorporará Alembic para migraciones incrementales sin pérdida de información.
