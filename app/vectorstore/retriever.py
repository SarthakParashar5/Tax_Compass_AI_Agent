"""
Tax Compass — Vector Store Retriever & Knowledge Ingestion

Manages the Qdrant vector store for Australian tax
legislation knowledge.  Equivalent to Copilot Studio's
"Knowledge" section (uploaded files / websites).

TWO KNOWLEDGE SOURCE METHODS:
─────────────────────────────
1. SEED DATA     — Core ATO knowledge hardcoded below (always loaded)
2. TEXT FILES     — Your .txt files from Copilot Studio uploaded into
                    the ``knowledge_sources/`` directory

HOW TO ADD YOUR COPILOT STUDIO TEXT FILES:
──────────────────────────────────────────
1. Create a folder called ``knowledge_sources/`` inside the project root:

       AI_Agent/
       ├── knowledge_sources/        ← PUT YOUR .txt FILES HERE
       │   ├── principal_legislation_taxation.txt
       │   ├── superannuation_legislative_instruments.txt
       │   ├── goods_and_services_tax.txt
       │   ├── trust_law_reference.txt
       │   └── ... (any other .txt files)
       ├── app/
       └── ...

2. Each .txt file will be:
   - Read automatically on startup
   - Split into chunks (~500 words each)
   - Embedded using the HuggingFace model
   - Stored in Qdrant for vector search

3. Metadata tags:
   - ``source``: filename
   - ``type``: "authoritative" (for ☑ Based on official sources badge)

4. Restart the agent server — files will be ingested automatically.
"""

from typing import List
from pathlib import Path
import hashlib
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from loguru import logger

from app.config import QDRANT_URL, QDRANT_API_KEY, QDRANT_COLLECTION_NAME
from app.vectorstore.embeddings import get_embedding_model


# ── Singleton client ──
_qdrant_client = None

# ── Path to external knowledge files ──
KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent.parent / "knowledge_sources"

# ── Embedding dimension for all-MiniLM-L6-v2 ──
EMBEDDING_DIMENSION = 384


def _get_client() -> QdrantClient:
    """Return the Qdrant client (lazy init)."""
    global _qdrant_client
    if _qdrant_client is None:
        if QDRANT_API_KEY:
            _qdrant_client = QdrantClient(
                url=QDRANT_URL,
                api_key=QDRANT_API_KEY,
                timeout=60,  # 60s timeout for cloud (international latency)
            )
        else:
            # Local Qdrant (no auth)
            _qdrant_client = QdrantClient(url=QDRANT_URL, timeout=60)

        logger.info(f"🗄️  Qdrant client connected → {QDRANT_URL}")
    return _qdrant_client


def _ensure_collection():
    """Create the collection if it doesn't exist."""
    client = _get_client()
    collections = [c.name for c in client.get_collections().collections]

    if QDRANT_COLLECTION_NAME not in collections:
        logger.info(f"📦 Creating Qdrant collection: {QDRANT_COLLECTION_NAME}")
        client.create_collection(
            collection_name=QDRANT_COLLECTION_NAME,
            vectors_config=VectorParams(
                size=EMBEDDING_DIMENSION,
                distance=Distance.COSINE,
            ),
        )
        logger.success(f"✅ Collection '{QDRANT_COLLECTION_NAME}' created")
    else:
        count = client.get_collection(QDRANT_COLLECTION_NAME).points_count
        logger.info(
            f"🗄️  Qdrant collection '{QDRANT_COLLECTION_NAME}' ready "
            f"({count} points)"
        )


# ──────────────────────────────────────────────────────────────
# Seed data — core Australian tax knowledge
# (Always loaded as baseline; your .txt files supplement this)
# ──────────────────────────────────────────────────────────────
_SEED_DOCUMENTS = [
    {
        "id": "tax_free_threshold",
        "text": (
            """
            The tax-free threshold in Australia is $18,200.
            If you earn less than $18,200 in a financial year, you generally
            do not need to pay income tax. This applies to Australian residents
            for tax purposes. Non-residents do not have a tax-free threshold.
            Reference: Income Tax Assessment Act 1997 (Cth) s 16-10.
            """
        ),
        "metadata": {"source": "ATO", "topic": "personal_tax", "type": "authoritative"},
    },
    {
        "id": "gst_threshold",
        "text": (
            """
            You must register for GST if your business has a GST turnover
            (gross income minus GST) of $75,000 or more ($150,000 for
            non-profit organisations). You must also register if you provide
            taxi or ride-sourcing services, regardless of turnover.
            Reference: A New Tax System (Goods and Services Tax) Act 1999 (Cth) s 23-5.
            """
        ),
        "metadata": {"source": "ATO", "topic": "business_tax", "type": "authoritative"},
    },
    {
        "id": "wfh_deductions",
        "text": (
            """
            If you work from home, you can claim deductions using the
            revised fixed rate method at 67 cents per hour from 1 July 2022.
            This covers electricity, phone, internet, stationery, and computer
            consumables. You need a record of actual hours worked from home.
            Additional expenses like office furniture depreciation can be claimed
            separately with receipts.
            Reference: Income Tax Assessment Act 1997 (Cth) s 8-1, Practical Compliance Guideline PCG 2023/1."""
        ),
        "metadata": {"source": "ATO", "topic": "personal_tax", "type": "authoritative"},
    },
    {
        "id": "trust_overview",
        "text": (
            """
            A trust is an obligation imposed on a person (trustee) to hold
            property or income for the benefit of others (beneficiaries).
            Common trust types in Australia include discretionary (family) trusts, unit trusts, hybrid trusts, and fixed trusts. Trusts are governed by a trust deed. The trustee is responsible for lodging the trust tax return and distributing income to beneficiaries.
            Trusts are taxed under Division 6 of the Income Tax Assessment Act 1936 (Cth).
            """
        ),
        "metadata": {"source": "ATO", "topic": "trust", "type": "authoritative"},
    },
    {
        "id": "superannuation_basics",
        "text": (
            """
            Employers must pay a minimum of 11.5% (2024-25) of an employee's ordinary time earnings as superannuation guarantee (SG). The SG rate is scheduled to increase to "12%" from 1 July 2025. Contributions are governed by the Superannuation Industry (Supervision) Act 1993 (Cth) (SIS Act) and Superannuation Guarantee (Administration) Act 1992 (Cth).
            """
        ),
        "metadata": {"source": "ATO", "topic": "personal_tax", "type": "authoritative"},
    },
    {
        "id": "bas_lodgement",
        "text": (
            """
            If registered for GST, you must lodge a Business Activity Statement 
            (BAS). BAS is usually lodged quarterly (by the 28th of the month 
            after the quarter ends). It reports GST collected, GST paid, 
            PAYG withholding, and PAYG instalments. Small businesses with 
            turnover under $10 million can report GST on a cash basis. 
            Reference: A New Tax System (Goods and Services Tax) Act 1999 (Cth).
            """
        ),
        "metadata": {"source": "ATO", "topic": "business_tax", "type": "authoritative"},
    },
    {
        "id": "cgt_basics",
        "text": (
            """
            Capital Gains Tax (CGT) applies when you dispose of a CGT asset 
            such as shares, property (not your main residence), or a business. 
            A CGT event happens at the time of disposal under s104-10 of the 
            Income Tax Assessment Act 1997 (Cth). The capital gain is the 
            difference between cost base (s110-25) and disposal proceeds. 
            Individuals and trusts may be eligible for a 50% CGT discount 
            (s115-25) if the asset was held for more than 12 months.
            Small business CGT concessions are available under Division 152.
            """
        ),
        "metadata": {"source": "ATO", "topic": "cgt", "type": "authoritative"},
    },
    {
        "id": "division_7a",
        "text": (
            """
            Division 7A of the Income Tax Assessment Act 1936 (Cth) treats
            certain payments, loans, and debt forgiveness by private companies
            to shareholders or their associates as unfranked dividends.
            A complying Division 7A loan agreement requires minimum annual
            repayments with benchmark interest rate, and maximum term of
            7 years (unsecured) or 25 years (secured by real property).
            Non-compliance results in the loan amount being deemed a dividend
            in the year the payment or loan was made.
            """
        ),
        "metadata": {"source": "ATO", "topic": "business_tax", "type": "authoritative"},
    },
    {
        "id": "part_iva",
        "text": (
            """
            Part IVA of the Income Tax Assessment Act 1936 (Cth) is the
            general anti-avoidance provision. It applies where a taxpayer
            obtains a tax benefit in connection with a scheme, and a person
            entered into the scheme for the dominant purpose of obtaining
            that tax benefit. The Commissioner may make a determination to
            cancel the tax benefit. Penalties of up to 50% (or "75%" for
            intentional disregard) may apply. The 'dominant purpose' test
            was considered in FCT v Spotless Services Ltd (1996) 186 CLR 404.
            """
        ),
        "metadata": {"source": "ATO", "topic": "tax_planning", "type": "authoritative"},
    },
    {
        "id": "fbt_basics",
        "text": (
            """
            Fringe Benefits Tax (FBT) is paid by employers on certain benefits
            provided to employees or their associates. The FBT year runs from
            1 April to 31 March. Common fringe benefits include car benefits,
            expense payment fringe benefits, and entertainment. The FBT rate
            is 47% (2024-25). Some benefits are exempt, such as portable
            electronic devices primarily for work use.
            Reference: Fringe Benefits Tax Assessment Act 1986 (Cth).
            """
        ),
        "metadata": {"source": "ATO", "topic": "business_tax", "type": "authoritative"},
    },
    {
        "id": "psi_rules",
        "text": (
            """
            Personal Services Income (PSI) rules apply where income is mainly
            a reward for the personal efforts or skills of an individual.
            If PSI rules apply, deductions are limited to those available to
            employees. The PSI rules are in Division 85 and Part 2-42 of the
            Income Tax Assessment Act 1997 (Cth). Key tests include the
            results test, unrelated clients test, and employment test.
            """
        ),
        "metadata": {"source": "ATO", "topic": "business_tax", "type": "authoritative"},
    },
    {
        "id": "residency_test",
        "text": (
            """
            "Australian tax residency is determined by several tests: "
            the resides test (ordinary concepts), the domicile test,
            the 183-day test, and the Commonwealth superannuation test.
            Residents are taxed on worldwide income. Non-residents are
            only taxed on Australian-sourced income and do not receive
            the tax-free threshold.
            Reference: Income Tax Assessment Act 1936 (Cth) s 6(1).
            """
        ),
        "metadata": {"source": "ATO", "topic": "personal_tax", "type": "authoritative"},
    },
]


# ──────────────────────────────────────────────────────────────
# Text file chunking utility
# ──────────────────────────────────────────────────────────────
def _chunk_text(text: str, chunk_size: int = 1500, overlap: int = 200) -> List[str]:
    """
    Split text into overlapping chunks.

    Parameters
    ----------
    text : str
        Full document text.
    chunk_size : int
        Max characters per chunk (~500 words).
    overlap : int
        Overlap between chunks for context continuity.

    Returns
    -------
    list[str]
        List of text chunks.
    """
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        # Try to break at last sentence boundary
        if end < len(text):
            last_period = chunk.rfind(". ")
            last_newline = chunk.rfind("\n")
            break_point = max(last_period, last_newline)
            if break_point > chunk_size // 2:
                chunk = chunk[: break_point + 1]
                end = start + break_point + 1

        chunks.append(chunk.strip())
        start = end - overlap

    return [c for c in chunks if len(c) > 50]  # Skip tiny fragments


# ──────────────────────────────────────────────────────────────
# Deterministic ID helper
# ──────────────────────────────────────────────────────────────
def _str_to_uuid(text: str) -> str:
    """Convert a string to a deterministic UUID string for Qdrant point IDs."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, text))


def _points_exist(client: QdrantClient, point_ids: list) -> bool:
    """
    Check if specific point IDs already exist in the Qdrant collection.
    Returns True if ALL points exist.
    """
    try:
        result = client.retrieve(
            collection_name=QDRANT_COLLECTION_NAME,
            ids=point_ids,
            with_payload=False,
            with_vectors=False,
        )
        return len(result) == len(point_ids)
    except Exception:
        return False


def _get_file_content_hash(content: str) -> str:
    """Return a short SHA-256 hash of the file content for change detection."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]


# ──────────────────────────────────────────────────────────────
# Knowledge file ingestion
# ──────────────────────────────────────────────────────────────
def _ingest_knowledge_files() -> int:
    """
    Read all .txt files from ``knowledge_sources/`` directory,
    chunk them, embed them, and store in Qdrant.

    Skips files that are already ingested and unchanged
    (detected via content hash stored in Qdrant payload).

    Returns the number of NEW chunks ingested.
    """
    if not KNOWLEDGE_DIR.exists():
        logger.info(
            f"📂 No knowledge_sources/ directory found at {KNOWLEDGE_DIR}. "
            f"Create it and add your .txt files to enable knowledge ingestion."
        )
        return 0

    txt_files = list(KNOWLEDGE_DIR.glob("*.txt"))
    if not txt_files:
        logger.info("📂 knowledge_sources/ exists but contains no .txt files")
        return 0

    logger.info(f"📚 Found {len(txt_files)} knowledge source files to check")

    client = _get_client()
    embedding_model = get_embedding_model()
    total_chunks = 0

    for file_path in txt_files:
        filename = file_path.name

        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            logger.error(f"   ❌ Could not read {filename}: {e}")
            continue

        if not content.strip():
            logger.warning(f"   ⚠️  {filename} is empty — skipping")
            continue

        # ── Check if this file is already ingested with same content ──
        content_hash = _get_file_content_hash(content)
        marker_id = _str_to_uuid(f"file_marker_{filename}")

        try:
            existing = client.retrieve(
                collection_name=QDRANT_COLLECTION_NAME,
                ids=[marker_id],
                with_payload=True,
                with_vectors=False,
            )
            if existing and existing[0].payload.get("content_hash") == content_hash:
                logger.info(f"   ⏭️  {filename} — already ingested (unchanged), skipping")
                continue
        except Exception:
            pass  # First time — proceed with ingestion

        logger.info(f"📄 Processing: {filename}")
        chunks = _chunk_text(content)
        logger.info(f"   📝 Split into {len(chunks)} chunks")

        points_batch = []
        for i, chunk in enumerate(chunks):
            # Create deterministic ID based on file + content
            chunk_id = _str_to_uuid(f"{filename}_{i}_{chunk[:100]}")

            embedding = embedding_model.embed_documents([chunk])[0]

            points_batch.append(
                PointStruct(
                    id=chunk_id,
                    vector=embedding,
                    payload={
                        "text": chunk,
                        "source": filename,
                        "topic": _detect_topic_from_filename(filename),
                        "type": "authoritative",
                        "chunk_index": i,
                    },
                )
            )

        # ── Store a marker point with the content hash ──
        # (zero-vector marker — used only for change detection, not search)
        points_batch.append(
            PointStruct(
                id=marker_id,
                vector=[0.0] * EMBEDDING_DIMENSION,
                payload={
                    "text": "",
                    "source": filename,
                    "type": "file_marker",
                    "content_hash": content_hash,
                },
            )
        )

        # Upsert in small batches (32) to avoid timeout on cloud
        batch_size = 32
        for j in range(0, len(points_batch), batch_size):
            batch = points_batch[j : j + batch_size]
            client.upsert(
                collection_name=QDRANT_COLLECTION_NAME,
                points=batch,
            )
            total_chunks += len(batch)
            logger.debug(f"   ↳ Upserted batch {j // batch_size + 1} ({len(batch)} points)")

    if total_chunks:
        logger.success(f"✅ Ingested {total_chunks} new chunks from knowledge files")
    else:
        logger.info("📚 All knowledge files already up-to-date — no re-ingestion needed")
    return total_chunks


def _detect_topic_from_filename(filename: str) -> str:
    """Guess the topic category from the filename."""
    name_lower = filename.lower()

    if "gst" in name_lower or "goods_and_services" in name_lower:
        return "business_tax"
    if "superannuation" in name_lower or "super" in name_lower:
        return "personal_tax"
    if "trust" in name_lower:
        return "trust"
    if "cgt" in name_lower or "capital_gain" in name_lower:
        return "cgt"
    if "legislation" in name_lower or "principal" in name_lower:
        return "legislation"
    if "planning" in name_lower:
        return "tax_planning"
    if "fbt" in name_lower or "fringe" in name_lower:
        return "business_tax"

    return "general"


# ──────────────────────────────────────────────────────────────
# Initialisation (called at startup)
# ──────────────────────────────────────────────────────────────
def initialise_vectorstore() -> None:
    """
    Seed the Qdrant collection with:
    1. Core ATO seed knowledge (hardcoded above)
    2. External .txt files from knowledge_sources/

    Called once at application startup.
    Skips seeding if data already exists (fast startup on re-runs).
    """
    _ensure_collection()
    client = _get_client()

    # ── Check if seed data already exists ──
    seed_ids = [_str_to_uuid(doc["id"]) for doc in _SEED_DOCUMENTS]
    if _points_exist(client, seed_ids):
        logger.info(
            f"⏭️  Seed data already exists ({len(_SEED_DOCUMENTS)} docs) — skipping re-embedding"
        )
    else:
        # ── Seed core knowledge (first time or after collection reset) ──
        embedding_model = get_embedding_model()
        logger.info(f"🌱 Seeding {len(_SEED_DOCUMENTS)} core knowledge documents…")

        points_batch = []
        for doc in _SEED_DOCUMENTS:
            point_id = _str_to_uuid(doc["id"])
            embedding = embedding_model.embed_documents([doc["text"]])[0]

            points_batch.append(
                PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "text": doc["text"],
                        **doc["metadata"],
                    },
                )
            )

        client.upsert(
            collection_name=QDRANT_COLLECTION_NAME,
            points=points_batch,
        )
        logger.success(f"✅ Seeded {len(points_batch)} core documents")

    # ── Ingest external knowledge files (skips unchanged files) ──
    _ingest_knowledge_files()

    final_count = client.get_collection(QDRANT_COLLECTION_NAME).points_count
    logger.success(f"📊 Total knowledge base: {final_count} documents")


# ──────────────────────────────────────────────────────────────
# Retrieval function
# ──────────────────────────────────────────────────────────────
def retrieve_relevant_context(
    query: str, top_k: int = 4
) -> tuple:
    """
    Retrieve the most relevant knowledge passages for a user query.

    Includes graceful degradation - returns fallback message if Qdrant fails.

    Parameters
    ----------
    query : str
        The user's question.
    top_k : int
        Number of results to retrieve (default 4).

    Returns
    -------
    tuple[str, list[dict]]
        A tuple of:
        - Concatenated relevant passages with source citations
          and authority labels (str).
        - Structured source metadata list for the API response (list[dict]).
          Each dict has: source, topic, relevance_score, type, snippet.
    """
    try:
        client = _get_client()
        embedding_model = get_embedding_model()

        query_embedding = embedding_model.embed_query(query)

        response = client.query_points(
            collection_name=QDRANT_COLLECTION_NAME,
            query=query_embedding,
            limit=top_k,
        )
        results = response.points

        if not results:
            return "No relevant knowledge found in knowledge base.", []

        passages: List[str] = []
        sources: List[dict] = []

        for hit in results:
            payload = hit.payload
            source = payload.get("source", "Unknown")
            topic = payload.get("topic", "general")
            auth_type = payload.get("type", "general")
            doc_text = payload.get("text", "")
            relevance_pct = round(hit.score * 100, 1)
            relevance = f"{relevance_pct:.0f}%"

            authority_badge = ""
            if auth_type == "authoritative":
                authority_badge = " [Authoritative]"

            passages.append(
                f"[Source: {source} | Topic: {topic} | "
                f"Relevance: {relevance}{authority_badge}]\n{doc_text}"
            )

            # Structured source for API response
            snippet = doc_text.strip()[:200] + ("…" if len(doc_text.strip()) > 200 else "")
            sources.append({
                "source": source,
                "topic": topic,
                "relevance_score": relevance_pct,
                "type": auth_type,
                "snippet": snippet,
            })

        context_str = "\n\n---\n\n".join(passages)
        return context_str, sources

    except Exception as e:
        logger.error(f"Error during retrieval: {e}")
        return (
            "I apologise, but I am currently unable to access the tax knowledge database. Please try again later.",
            [],
        )
