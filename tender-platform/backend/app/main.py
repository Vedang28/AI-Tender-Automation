"""
FastAPI Application Entry Point
AI Tender Automation Platform — Phase 2
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import structlog

from app.database import engine, Base
from app.routers import auth, documents, tenders, fields, exports, approvals

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Starting AI Tender Platform API", version="1.0.0")
    yield
    log.info("Shutting down API")


app = FastAPI(
    title="AI Tender Automation Platform",
    description="Phase 2 — AI-powered tender review workflow with export generation",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────
origins = [
    "http://localhost:3000",
    "http://localhost:3001",
    os.environ.get("FRONTEND_URL", "http://localhost:3000"),
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────
app.include_router(auth.router,      prefix="/api/v1/auth",      tags=["Auth"])
app.include_router(documents.router, prefix="/api/v1/documents",  tags=["Documents"])
app.include_router(tenders.router,   prefix="/api/v1/tenders",    tags=["Tenders"])
app.include_router(fields.router,    prefix="/api/v1/tenders",    tags=["Fields"])
app.include_router(approvals.router)
app.include_router(exports.router,   prefix="/api/v1/tenders",    tags=["Exports"])


# ── Health Endpoints ──────────────────────────────────────────────────
@app.get("/api/v1/health", tags=["Health"])
async def health():
    """Basic liveness probe."""
    return {"status": "ok", "service": "tender-api", "version": "1.0.0"}


@app.get("/api/v1/health/ready", tags=["Health"])
async def readiness():
    """Readiness probe — checks all downstream dependencies."""
    import asyncpg
    import redis.asyncio as aioredis
    from minio import Minio
    import httpx

    checks: dict = {}

    # PostgreSQL
    try:
        conn = await asyncpg.connect(
            os.environ.get("DATABASE_URL_SYNC", "").replace("+asyncpg", "")
        )
        await conn.close()
        checks["postgres"] = "ok"
    except Exception as e:
        checks["postgres"] = f"error: {e}"

    # Redis
    try:
        r = aioredis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379"))
        await r.ping()
        await r.close()
        checks["redis"] = "ok"
    except Exception as e:
        checks["redis"] = f"error: {e}"

    # MinIO
    try:
        client = Minio(
            os.environ.get("MINIO_URL", "localhost:9000").replace("http://", ""),
            access_key=os.environ.get("MINIO_ACCESS_KEY", "minioadmin"),
            secret_key=os.environ.get("MINIO_SECRET_KEY", "minioadmin123"),
            secure=False,
        )
        list(client.list_buckets())
        checks["minio"] = "ok"
    except Exception as e:
        checks["minio"] = f"error: {e}"

    # Ollama
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{os.environ.get('OLLAMA_URL', 'http://localhost:11434')}/api/tags")
            checks["ollama"] = "ok" if resp.status_code == 200 else f"status {resp.status_code}"
    except Exception as e:
        checks["ollama"] = f"error: {e}"

    all_ok = all(v == "ok" for v in checks.values())
    return {"status": "ready" if all_ok else "degraded", "checks": checks}
