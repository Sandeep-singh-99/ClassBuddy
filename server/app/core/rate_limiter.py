import os
import sys
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi.responses import JSONResponse


def ai_rate_limit_key(request: Request) -> str:
    return str(getattr(request.state, "user_id", get_remote_address(request)))


def _build_redis_storage_uri() -> str | None:
    if "pytest" in sys.modules or os.getenv("ENV", "").lower() == "test":
        return None
    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        return redis_url
    host = os.getenv("REDIS_HOST")
    if not host:
        return None
    port = os.getenv("REDIS_PORT", "6379")
    user = os.getenv("REDIS_USER", "")
    password = os.getenv("REDIS_PASSWORD", "")
    auth = f"{user}:{password}@" if password else ""
    return f"redis://{auth}{host}:{port}/0"


_storage_uri = _build_redis_storage_uri()
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=_storage_uri,
    in_memory_fallback_enabled=True,
)


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many requests. Please try again later."}
    )
