"""
Tax Compass — PDF Storage Service

Abstracts PDF file storage behind a unified interface.
Supports two backends:

  1. **S3**    — If S3_BUCKET_NAME is configured, PDFs are uploaded
                 to S3 and pre-signed download URLs are generated.
  2. **Local** — Falls back to local disk (generated_pdfs/) when
                 S3 is not configured.

Usage:
    from app.tools.pdf_storage import store_pdf, get_download_url

    url = store_pdf("/path/to/file.pdf", "TRUST-ABC123_Smith.pdf")
    download_link = get_download_url("TRUST-ABC123_Smith.pdf")
"""

from pathlib import Path
from loguru import logger

from app.config import (
    S3_BUCKET_NAME,
    S3_REGION,
    S3_PDF_PREFIX,
    S3_PRESIGNED_EXPIRY,
    PDF_STORAGE_DIR,
)

# ── S3 client (lazy init) ──
_s3_client = None


def _get_s3_client():
    """Lazily initialize the boto3 S3 client."""
    global _s3_client
    if _s3_client is None:
        import boto3
        _s3_client = boto3.client("s3", region_name=S3_REGION)
    return _s3_client


def is_s3_enabled() -> bool:
    """Check if S3 storage is configured."""
    return bool(S3_BUCKET_NAME)


def store_pdf(local_path: str, filename: str) -> dict:
    """
    Store a PDF file and return storage metadata.

    If S3 is configured, uploads to S3 and returns a pre-signed URL.
    Otherwise, returns the local file path.

    Returns:
        dict with keys: storage_type, location, download_url
    """
    if is_s3_enabled():
        return _store_s3(local_path, filename)
    return _store_local(local_path, filename)


def get_download_url(filename: str) -> str:
    """Get a download URL for a previously stored PDF."""
    if is_s3_enabled():
        return _generate_presigned_url(filename)
    # Local: return relative path (API must serve this)
    return f"/compass/documents/download/{filename}"


# ─────────────────────────────────────
# S3 Backend
# ─────────────────────────────────────
def _store_s3(local_path: str, filename: str) -> dict:
    """Upload PDF to S3 and return metadata with pre-signed URL."""
    s3 = _get_s3_client()
    s3_key = f"{S3_PDF_PREFIX}{filename}"

    try:
        s3.upload_file(
            local_path,
            S3_BUCKET_NAME,
            s3_key,
            ExtraArgs={
                "ContentType": "application/pdf",
                "ContentDisposition": f'attachment; filename="{filename}"',
            },
        )
        download_url = _generate_presigned_url(filename)

        logger.success(f"☁️  PDF uploaded to S3: s3://{S3_BUCKET_NAME}/{s3_key}")

        return {
            "storage_type": "s3",
            "bucket": S3_BUCKET_NAME,
            "key": s3_key,
            "download_url": download_url,
        }
    except Exception as e:
        logger.error(f"❌ S3 upload failed, falling back to local: {e}")
        return _store_local(local_path, filename)


def _generate_presigned_url(filename: str) -> str:
    """Generate a time-limited pre-signed download URL."""
    s3 = _get_s3_client()
    s3_key = f"{S3_PDF_PREFIX}{filename}"

    url = s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": S3_BUCKET_NAME, "Key": s3_key},
        ExpiresIn=S3_PRESIGNED_EXPIRY,
    )
    return url


# ─────────────────────────────────────
# Local Backend
# ─────────────────────────────────────
def _store_local(local_path: str, filename: str) -> dict:
    """Store PDF locally (already on disk from generation)."""
    filepath = Path(local_path)

    if not filepath.exists():
        logger.error(f"❌ Local PDF not found: {local_path}")
        return {
            "storage_type": "local",
            "location": local_path,
            "download_url": "",
            "error": "File not found",
        }

    logger.info(f"📁 PDF stored locally: {filepath}")

    return {
        "storage_type": "local",
        "location": str(filepath),
        "download_url": f"/compass/documents/download/{filename}",
    }
