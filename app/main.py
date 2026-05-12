"""
Tax Compass — FastAPI Server

The HTTP interface for the Tax Compass LangGraph agent.
This replaces Copilot Studio's "Channels" / "Publish" layer.

Endpoints
─────────
POST /compass/chat          → Send a message, get agent response
POST /compass/conversation  → Start a new conversation session
GET  /compass/health        → Health check

Your NestJS backend (or Next.js frontend) calls these endpoints.
"""

import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config import (
    TAX_COMPASS_PORT,
    TAX_COMPASS_HOST,
    FRONTEND_ORIGIN,
    validate_config,
)
from app.agent.graph import compass_agent
from app.vectorstore.retriever import initialise_vectorstore
from app.tools.nestjs_client import close_client
from app.schemas.request_models import (
    ChatRequest,
    ConversationStartRequest,
    DocumentUnlockRequest,
)
from app.schemas.response_models import (
    ChatResponse,
    ConversationStartResponse,
    DocumentStatusResponse,
    HealthResponse,
)

# ──────────────────────────────────────────────
# Application lifespan (startup / shutdown)
# ──────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup tasks before the server accepts requests."""
    logger.info("🚀 Tax Compass Agent starting up…")
    validate_config()
    initialise_vectorstore()
    logger.success("✅ Tax Compass Agent is ready!")

    yield

    logger.info("🛑 Tax Compass Agent shutting down…")
    await close_client()
    logger.info("👋 Goodbye!")


# ──────────────────────────────────────────────
# FastAPI app
# ──────────────────────────────────────────────
app = FastAPI(
    title="Tax Compass — Australian Tax Assistant",
    description=(
        "LangGraph-powered AI agent for the Tax Compass platform. "
        "Replaces Copilot Studio with a fully custom, production-grade "
        "agent supporting chat, RAG, PDF generation, and payment workflows."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS — allow Next.js frontend & NestJS backend ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://tax.compass.deepmindz.co",  # Production frontend
        "http://localhost:3000",   # NestJS backend
        
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────

@app.get("/compass/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for load balancers / monitoring."""
    return HealthResponse()


@app.post("/compass/conversation", response_model=ConversationStartResponse)
async def start_conversation(request: ConversationStartRequest = None):
    """
    Start a new conversation session.

    Returns a unique ``thread_id`` that the frontend must include
    in all subsequent ``/compass/chat`` calls for this session.

    The ``session_mode`` controls agent behaviour:
    - **compass_ai** — Regular chat (default). No confidence headers.
    - **research** — Deep research mode. Confidence scores + structured analysis.
    - **order_document** — Trust/SMSF document intake workflow.
    """
    session_mode = (request.session_mode if request else None) or "compass_ai"
    thread_id = f"thread_{uuid.uuid4().hex[:12]}"

    # ── Mode-specific welcome messages ──
    if session_mode == "research":
        welcome_message = (
            "🔬 **Deep Research Session Started**\n\n"
            "All research conducted uses comprehensive deep research "
            "by default for thorough analysis and accurate results.\n\n"
            "Ask any tax or legal question to begin."
        )
    elif session_mode == "order_document":
        welcome_message = (
            "📄 **Document Order Session Started**\n\n"
            "I can help you prepare:\n"
            "• 🏢 Trust Deeds (Family, Discretionary, Unit, Hybrid)\n"
            "• 💼 SMSF Documents (Individual or Corporate Trustee)\n\n"
            "Which document would you like to order?"
        )
    else:
        welcome_message = (
            "👋 Hello! I'm **Compass AI**, your Australian tax assistant.\n\n"
            "I can help you with:\n"
            "• 📋 Tax questions & guidance\n"
            "• 🏢 GST registration & BAS\n"
            "• 💰 Deduction advice\n"
            "• 📄 Trust document generation\n"
            "• 📊 Tax summary reports\n\n"
            "How can I assist you today?"
        )

    logger.info(f"🆕 New conversation started: {thread_id} [mode={session_mode}]")

    return ConversationStartResponse(
        thread_id=thread_id,
        session_mode=session_mode,
        welcome_message=welcome_message,
        deep_research_enabled=(session_mode == "compass_ai"),
    )


@app.post("/compass/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a message to Compass AI and receive a response.

    The ``thread_id`` maintains conversation memory across
    multiple messages (equivalent to Copilot Studio sessions).

    Returns the AI response along with:
    - **sources** — knowledge sources referenced during RAG retrieval
    - **response_time_ms** — total processing time in milliseconds
    """
    logger.info(
        f"💬 Chat [{request.thread_id}]: {request.message[:80]}…"
    )

    config = {"configurable": {"thread_id": request.thread_id}}

    session_mode = request.session_mode or "compass_ai"

    try:
        start_time = time.perf_counter()

        input_state = {
            "messages": [("user", request.message)],
            "intent": "",
            "session_mode": session_mode,
            "user_info": request.user_info or {},
            "document_result": None,
            "retrieved_context": "",
            "sources": [],
        }

        result = await compass_agent.ainvoke(input_state, config)

        end_time = time.perf_counter()
        response_time_ms = int((end_time - start_time) * 1000)

        # Extract the final AI response
        messages = result.get("messages", [])
        ai_response = ""
        for msg in reversed(messages):
            if hasattr(msg, "type") and msg.type == "ai" and msg.content:
                ai_response = msg.content
                break

        if not ai_response:
            ai_response = "I apologise, I was unable to generate a response. Please try again."

        # Extract sources from agent state
        sources = result.get("sources") or []

        # ── Extract structured metadata from AI response ──
        confidence = None
        research_depth = None
        topic = None

        if session_mode == "research":
            # Parse confidence score from: **Confidence:** 0.xx | **Deep Search Completed**
            conf_match = re.search(
                r"\*\*Confidence:\*\*\s*([\d.]+)", ai_response
            )
            if conf_match:
                try:
                    confidence = round(float(conf_match.group(1)), 2)
                except ValueError:
                    confidence = None

            # Derive research_depth from confidence score
            if confidence is not None:
                research_depth = (
                    "Deep Research Completed"
                    if confidence >= 0.75
                    else "Verification Recommended"
                )

            # Parse Research Type from: **Research Type:** <label>
            topic_match = re.search(
                r"\*\*Research Type:\*\*\s*(.+)", ai_response
            )
            if topic_match:
                topic = topic_match.group(1).strip()
            else:
                # Fallback to intent-derived topic
                topic = (
                    result.get("intent", "general_chat")
                    .replace("_", " ")
                    .title()
                )

            # ── Strip the header lines from response text ──
            # Remove: **Confidence:** 0.xx | **Deep Search Completed**
            ai_response = re.sub(
                r"\*\*Confidence:\*\*\s*[\d.]+\s*\|\s*\*\*Deep Search Completed\*\*\s*\n?",
                "",
                ai_response,
            )
            # Remove: **Research Type:** <label>
            ai_response = re.sub(
                r"\*\*Research Type:\*\*\s*.+\n?",
                "",
                ai_response,
            )
            # Clean up any leading whitespace/newlines left behind
            ai_response = ai_response.lstrip("\n")

        else:
            # compass_ai / order_document — only topic, no confidence
            topic = (
                result.get("intent", "general_chat")
                .replace("_", " ")
                .title()
            )

        logger.success(
            f"✅ Response [{request.thread_id}] [mode={session_mode}] "
            f"[{response_time_ms}ms] [{len(sources)} sources] "
            f"[confidence={confidence}] [topic={topic}]: "
            f"{ai_response[:80]}…"
        )

        return ChatResponse(
            query=request.message,
            response=ai_response,
            thread_id=request.thread_id,
            session_mode=session_mode,
            intent=result.get("intent"),
            topic=topic,
            confidence=confidence,
            research_depth=research_depth,
            document_result=result.get("document_result"),
            sources=sources,
            response_time_ms=response_time_ms,
        )

    except Exception as e:
        logger.error(f"❌ Error processing chat: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {str(e)}",
        )


# ──────────────────────────────────────────────
# Run with uvicorn
# ──────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=TAX_COMPASS_HOST,
        port= TAX_COMPASS_PORT,
        reload=True,
        log_level="info",
    )
