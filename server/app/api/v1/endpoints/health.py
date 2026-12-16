import asyncio
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config.db import SessionLocal
from app.dependencies.redis_async_client import redis_async_client

router = APIRouter()


def _check_db() -> None:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    finally:
        db.close()


@router.get("/health", tags=["Health"])
async def health_check():
    db_ok = False
    redis_ok = False
    errors: dict[str, str] = {}

    try:
        await asyncio.to_thread(_check_db)
        db_ok = True
    except Exception as exc:
        errors["database"] = str(exc)

    try:
        await redis_async_client.ping()
        redis_ok = True
    except Exception as exc:
        errors["redis"] = str(exc)

    payload = {
        "status": "healthy" if (db_ok and redis_ok) else "unhealthy",
        "database": "connected" if db_ok else "disconnected",
        "redis": "connected" if redis_ok else "disconnected",
    }
    if errors:
        payload["errors"] = errors
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload,
        )

    return payload