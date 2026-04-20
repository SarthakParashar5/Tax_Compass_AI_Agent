"""
Compass AI — Central Configuration Module

Loads all environment variables and provides a single
source of truth for settings across the entire agent.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# ── Load .env from project root ──
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path)

# ──────────────────────────────────────────────
# Anthropic (Claude Sonnet)
# ──────────────────────────────────────────────
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL: str = "claude-sonnet-4-20250514"

# ──────────────────────────────────────────────
# NestJS Backend
# ──────────────────────────────────────────────
NESTJS_BACKEND_URL: str = os.getenv("NESTJS_BACKEND_URL", "http://localhost:3000")

# ──────────────────────────────────────────────
# FastAPI Server
# ──────────────────────────────────────────────
COMPASS_AI_HOST: str = os.getenv("COMPASS_AI_HOST", "0.0.0.0")
COMPASS_AI_PORT: int = int(os.getenv("COMPASS_AI_PORT", "8000"))

# ──────────────────────────────────────────────
# Vector Store (ChromaDB)
# ──────────────────────────────────────────────
CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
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
    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY == "your_anthropic_api_key_here":
        logger.warning(
            "⚠️  ANTHROPIC_API_KEY is not set! "
            "Claude reasoning will fail. Set it in .env"
        )
    else:
        logger.success("✅ ANTHROPIC_API_KEY loaded")

    logger.info(f"📡 NestJS backend  → {NESTJS_BACKEND_URL}")
    logger.info(f"🧠 Claude model    → {CLAUDE_MODEL}")
    logger.info(f"📁 PDF storage     → {PDF_STORAGE_DIR}")
    logger.info(f"🗄️  ChromaDB dir    → {CHROMA_PERSIST_DIR}")
    logger.info(f"🌐 CORS origin     → {FRONTEND_ORIGIN}")
