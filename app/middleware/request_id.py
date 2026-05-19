"""
Tax Compass — Request ID Middleware

Assigns a unique request ID (UUID) to every incoming request.
This enables end-to-end tracing across:
  Agent API → NestJS Backend → Frontend

The ID is:
  1. Generated or read from incoming X-Request-ID header
  2. Stored in request.state.request_id
  3. Added to the response as X-Request-ID header
  4. Injected into loguru context for structured logging
"""

import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from loguru import logger


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Attach a unique request ID to every request/response cycle."""

    async def dispatch(self, request: Request, call_next):
        # Use incoming ID if provided (for cross-service tracing),
        # otherwise generate a new one
        request_id = (
            request.headers.get("X-Request-ID")
            or f"req_{uuid.uuid4().hex[:16]}"
        )

        # Store on request state for endpoint access
        request.state.request_id = request_id

        # Bind to loguru context so all log lines in this request include it
        with logger.contextualize(request_id=request_id):
            response = await call_next(request)

        # Echo back in response header
        response.headers["X-Request-ID"] = request_id
        return response
