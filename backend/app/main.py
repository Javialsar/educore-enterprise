import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from sqlalchemy import text

from app.api.routes import router
from app.core.config import settings
from app.core.database import Base, engine
from app.core.observability import RequestContextMiddleware, prometheus_metrics
from app.models import entities  # noqa: F401

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # create_all keeps local development simple. Production uses the SQL migrations.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Plataforma educativa empresarial multiinstitución",
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_docs else None,
    lifespan=lifespan,
)
app.add_middleware(RequestContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health/live", tags=["operability"])
def liveness():
    return {"status": "ok", "version": settings.app_version, "environment": settings.environment}


@app.get("/health/ready", tags=["operability"])
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready", "database": "ok"}
    except Exception:
        return PlainTextResponse("not ready", status_code=503)


@app.get("/metrics", response_class=PlainTextResponse, include_in_schema=False)
def metrics():
    return prometheus_metrics()
