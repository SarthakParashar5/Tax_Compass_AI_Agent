"""
Tax Compass — Central Configuration Module

Loads all environment variables and provides a single
source of truth for settings across the entire agent.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# ── Load .env from project root ──
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path, override=True)

# ──────────────────────────────────────────────
# LLM Provider (Anthropic Claude — Direct API)
# ──────────────────────────────────────────────
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")

# ──────────────────────────────────────────────
# NestJS Backend
# ──────────────────────────────────────────────
NESTJS_BACKEND_URL: str = os.getenv("NESTJS_BACKEND_URL", "http://localhost:3000")

# ──────────────────────────────────────────────
# FastAPI Server
# ──────────────────────────────────────────────
TAX_COMPASS_HOST: str = os.getenv("TAX_COMPASS_HOST", "0.0.0.0")
TAX_COMPASS_PORT: int = int(os.getenv("TAX_COMPASS_PORT", "8000"))

# ──────────────────────────────────────────────
# Vector Store (Qdrant Cloud)
# ──────────────────────────────────────────────
QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")
QDRANT_COLLECTION_NAME: str = os.getenv("QDRANT_COLLECTION_NAME", "compass_ai_knowledge")
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# ──────────────────────────────────────────────
# PDF Storage
# ──────────────────────────────────────────────
PDF_STORAGE_DIR: str = os.getenv("PDF_STORAGE_DIR", "./generated_pdfs")
Path(PDF_STORAGE_DIR).mkdir(parents=True, exist_ok=True)

# ── S3 PDF Storage (optional — falls back to local if not set) ──
S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME", "")
S3_REGION: str = os.getenv("S3_REGION", "ap-southeast-2")
S3_PDF_PREFIX: str = os.getenv("S3_PDF_PREFIX", "generated-pdfs/")
S3_PRESIGNED_EXPIRY: int = int(os.getenv("S3_PRESIGNED_EXPIRY", "3600"))

# ──────────────────────────────────────────────
# CRAG (Corrective RAG) Settings
# ──────────────────────────────────────────────
TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")
CRAG_GRADER_MODEL: str = os.getenv("CRAG_GRADER_MODEL", "claude-sonnet-4-6")

# ──────────────────────────────────────────────
# CORS
# ──────────────────────────────────────────────
FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3001")

# ──────────────────────────────────────────────
# API Authentication
# ──────────────────────────────────────────────
API_SECRET_KEY: str = os.getenv("API_SECRET_KEY", "")
AUTH_ENABLED: bool = os.getenv("AUTH_ENABLED", "false").lower() == "true"

# ──────────────────────────────────────────────
# Redis (Conversation Memory Persistence)
# ──────────────────────────────────────────────
REDIS_URL: str = os.getenv("REDIS_URL", "")

# ──────────────────────────────────────────────
# Rate Limiting
# ──────────────────────────────────────────────
RATE_LIMIT_CHAT: str = os.getenv("RATE_LIMIT_CHAT", "20/minute")
RATE_LIMIT_GENERAL: str = os.getenv("RATE_LIMIT_GENERAL", "60/minute")

# ──────────────────────────────────────────────
# Startup validation
# ──────────────────────────────────────────────
def validate_config() -> None:
    """Warn if critical env vars are missing."""
    logger.success(f"✅ Claude model     → {CLAUDE_MODEL}")

    if not ANTHROPIC_API_KEY:
        logger.warning("⚠️  ANTHROPIC_API_KEY is not set!")
    else:
        logger.success(f"✅ Anthropic API    → ...{ANTHROPIC_API_KEY[-8:]}")

    if not QDRANT_API_KEY:
        logger.warning("⚠️  QDRANT_API_KEY is not set!")
    else:
        logger.success(f"✅ Qdrant API       → ...{QDRANT_API_KEY[-8:]}")

    logger.info(f"📡 NestJS backend  → {NESTJS_BACKEND_URL}")
    logger.info(f"📁 PDF storage     → {PDF_STORAGE_DIR}")
    logger.info(f"🗄️  Qdrant URL      → {QDRANT_URL}")
    logger.info(f"🗄️  Qdrant collection → {QDRANT_COLLECTION_NAME}")
    logger.info(f"🌐 CORS origin     → {FRONTEND_ORIGIN}")

    # ── CRAG settings ──
    logger.info(f"🔍 CRAG grader     → {CRAG_GRADER_MODEL}")
    if TAVILY_API_KEY:
        logger.success(f"✅ Tavily API      → ...{TAVILY_API_KEY[-8:]}")
    else:
        logger.warning("⚠️  TAVILY_API_KEY not set — web search fallback disabled")

    # ── Production hardening ──
    if AUTH_ENABLED:
        if API_SECRET_KEY:
            logger.success(f"🔐 API Auth        → enabled (key ...{API_SECRET_KEY[-8:]})")
        else:
            logger.error("🔐 AUTH_ENABLED=true but API_SECRET_KEY is empty!")
    else:
        logger.warning("🔓 API Auth        → disabled (set AUTH_ENABLED=true)")

    if REDIS_URL:
        logger.success(f"🗂️  Redis memory    → {REDIS_URL.split('@')[-1] if '@' in REDIS_URL else REDIS_URL}")
    else:
        logger.warning("🗂️  Redis not set   → using in-memory (conversations lost on restart)")

    if S3_BUCKET_NAME:
        logger.success(f"☁️  S3 PDF storage  → {S3_BUCKET_NAME} ({S3_REGION})")
    else:
        logger.info(f"📁 PDF storage     → local ({PDF_STORAGE_DIR})")

    logger.info(f"⏱️  Rate limits     → chat: {RATE_LIMIT_CHAT}, general: {RATE_LIMIT_GENERAL}")
