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
CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-opus-4-20250514")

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

# Ensure PDF directory exists at startup
Path(PDF_STORAGE_DIR).mkdir(parents=True, exist_ok=True)

# ──────────────────────────────────────────────
# CORS
# ──────────────────────────────────────────────
FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3001")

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
