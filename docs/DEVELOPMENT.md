# Local Development

## Requirements

- Docker and Docker Compose, or
- Python 3.12, Node.js 22, and PostgreSQL 16.

## Fast path

```bash
docker compose up --build
```

## Native validation

```bash
make install
make verify
```

## URLs

- Web: http://localhost:5173
- API: http://localhost:8000
- OpenAPI: http://localhost:8000/docs

## Configuration

Copy `.env.example` to `.env`. Never use example credentials or secrets in production.
