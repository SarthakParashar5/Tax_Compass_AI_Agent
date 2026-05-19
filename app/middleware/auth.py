"""
Tax Compass — API Key Authentication Middleware

Validates that incoming requests carry a valid API secret key.
The NestJS backend (or any authorized caller) must include:

    X-API-Key: <secret>

in every request header.

Behaviour:
  - AUTH_ENABLED=false (default) → middleware is a no-op, all requests pass
  - AUTH_ENABLED=true → every non-health endpoint requires a valid key
  - /compass/health and /docs are always public (for load balancers)
"""

import time
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from loguru import logger

from app.config import API_SECRET_KEY, AUTH_ENABLED

# Paths that never require auth
PUBLIC_PATHS = {
    "/compass/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/metrics",
}


class APIKeyAuthMiddleware(BaseHTTPMiddleware):
    """Reject requests without a valid X-API-Key header."""

    async def dispatch(self, request: Request, call_next):
        # Skip auth if disabled or path is public
        if not AUTH_ENABLED or request.url.path in PUBLIC_PATHS:
            return await call_next(request)

        api_key = request.headers.get("X-API-Key") or request.headers.get("x-api-key")

        if not api_key:
            logger.warning(
                f"🚫 Auth failed — no API key | {request.method} {request.url.path} | "
                f"IP: {request.client.host if request.client else 'unknown'}"
            )
            return JSONResponse(
                status_code=401,
                content={
                    "error": "authentication_required",
                    "message": "Missing X-API-Key header",
                },
            )

        if api_key != API_SECRET_KEY:
            logger.warning(
                f"🚫 Auth failed — invalid key | {request.method} {request.url.path} | "
                f"IP: {request.client.host if request.client else 'unknown'}"
            )
            return JSONResponse(
                status_code=403,
                content={
                    "error": "forbidden",
                    "message": "Invalid API key",
                },
            )

        return await call_next(request)
