"""
Tax Compass — NestJS Backend HTTP Client

Centralised async HTTP client for communicating with
the NestJS backend.  All tool nodes use this client
instead of making raw requests.
"""

import httpx
from typing import Any, Dict, Optional
from loguru import logger
from app.config import NESTJS_BACKEND_URL


# ── Shared async client (connection pooling) ──
_client: Optional[httpx.AsyncClient] = None


def get_client() -> httpx.AsyncClient:
    """Return a singleton async HTTP client for NestJS calls."""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            base_url=NESTJS_BACKEND_URL,
            timeout=30.0,
            headers={"Content-Type": "application/json"},
        )
    return _client


async def close_client() -> None:
    """Gracefully close the HTTP client (called on shutdown)."""
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
        _client = None


async def post_to_nestjs(
    endpoint: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """
    POST JSON to a NestJS endpoint and return parsed response.

    Parameters
    ----------
    endpoint : str
        Path like ``/documents/trust``
    payload : dict
        JSON body

    Returns
    -------
    dict
        Parsed JSON response from NestJS
    """
    client = get_client()
    url = endpoint if endpoint.startswith("/") else f"/{endpoint}"

    logger.info(f"📡 POST {NESTJS_BACKEND_URL}{url}")
    logger.debug(f"   Payload: {payload}")

    try:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        logger.success(f"   ✅ Response: {data}")
        return data

    except httpx.HTTPStatusError as exc:
        logger.error(
            f"   ❌ NestJS returned {exc.response.status_code}: "
            f"{exc.response.text}"
        )
        return {
            "error": True,
            "status_code": exc.response.status_code,
            "detail": exc.response.text,
        }

    except httpx.ConnectError:
        logger.error(f"   ❌ Cannot connect to NestJS at {NESTJS_BACKEND_URL}")
        return {
            "error": True,
            "detail": f"Cannot connect to NestJS backend at {NESTJS_BACKEND_URL}. Is it running?",
        }


async def get_from_nestjs(endpoint: str) -> Dict[str, Any]:
    """GET from a NestJS endpoint and return parsed response."""
    client = get_client()
    url = endpoint if endpoint.startswith("/") else f"/{endpoint}"

    logger.info(f"📡 GET {NESTJS_BACKEND_URL}{url}")

    try:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()
        logger.success(f"   ✅ Response: {data}")
        return data

    except httpx.HTTPStatusError as exc:
        logger.error(
            f"   ❌ NestJS returned {exc.response.status_code}: "
            f"{exc.response.text}"
        )
        return {
            "error": True,
            "status_code": exc.response.status_code,
            "detail": exc.response.text,
        }

    except httpx.ConnectError:
        logger.error(f"   ❌ Cannot connect to NestJS at {NESTJS_BACKEND_URL}")
        return {
            "error": True,
            "detail": f"Cannot connect to NestJS backend at {NESTJS_BACKEND_URL}. Is it running?",
        }
