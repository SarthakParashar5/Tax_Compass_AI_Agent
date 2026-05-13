"""
Tax Compass — Embedding Service

Initialises the embedding model used for converting
tax legislation text into vectors for Qdrant storage.
"""

from langchain_huggingface import HuggingFaceEmbeddings
from app.config import EMBEDDING_MODEL
from loguru import logger


_embeddings = None


def get_embedding_model() -> HuggingFaceEmbeddings:
    """
    Return a singleton HuggingFace embedding model.

    Uses ``all-MiniLM-L6-v2`` by default — a lightweight
    384-dim model ideal for semantic search over legislation text.
    """
    global _embeddings
    if _embeddings is None:
        logger.info(f"🔄 Loading embedding model: {EMBEDDING_MODEL}")
        _embeddings = HuggingFaceEmbeddings(
            model_name=f"sentence-transformers/{EMBEDDING_MODEL}",
            model_kwargs={"device": "cpu"}, # to be changed to cuda when deployed on AWS
            encode_kwargs={"normalize_embeddings": True},
        )
        logger.success(f"✅ Embedding model loaded: {EMBEDDING_MODEL}")
    return _embeddings
