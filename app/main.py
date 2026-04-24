"""
Compass AI — FastAPI Server

The HTTP interface for the Compass AI LangGraph agent.
This replaces Copilot Studio's "Channels" / "Publish" layer.

Endpoints
─────────
POST /compass/chat          → Send a message, get agent response
POST /compass/conversation  → Start a new conversation session
GET  /compass/health        → Health check

Your NestJS backend (or Next.js frontend) calls these endpoints.
"""

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config import (
    COMPASS_AI_HOST,
    COMPASS_AI_PORT,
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
    logger.info("🚀 Compass AI Agent starting up…")
    validate_config()
    initialise_vectorstore()
    logger.success("✅ Compass AI Agent is ready!")

    yield

    # Shutdown
    logger.info("🛑 Compass AI Agent shutting down…")
    await close_client()
    logger.info("👋 Goodbye!")


# ──────────────────────────────────────────────
# FastAPI app
# ──────────────────────────────────────────────
app = FastAPI(
    title="Compass AI — Australian Tax Assistant",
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
        FRONTEND_ORIGIN,
        "http://localhost:3000",   # NestJS backend
        "https://tax.compass.deepmindz.co",  # Production frontend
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
    """
    thread_id = f"thread_{uuid.uuid4().hex[:12]}"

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

    logger.info(f"🆕 New conversation started: {thread_id}")

    return ConversationStartResponse(
        thread_id=thread_id,
        welcome_message=welcome_message,
    )


@app.post("/compass/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a message to Compass AI and receive a response.

    The ``thread_id`` maintains conversation memory across
    multiple messages (equivalent to Copilot Studio sessions).
    """
    logger.info(
        f"💬 Chat [{request.thread_id}]: {request.message[:80]}…"
    )

    config = {"configurable": {"thread_id": request.thread_id}}

    try:
        # Build initial state
        input_state = {
            "messages": [("user", request.message)],
            "intent": "",
            "user_info": request.user_info or {},
            "document_result": None,
            "retrieved_context": "",
        }

        # Invoke the agent graph
        result = await compass_agent.ainvoke(input_state, config)

        # Extract the final AI response
        messages = result.get("messages", [])
        ai_response = ""
        for msg in reversed(messages):
            if hasattr(msg, "type") and msg.type == "ai" and msg.content:
                ai_response = msg.content
                break

        if not ai_response:
            ai_response = "I apologise, I was unable to generate a response. Please try again."

        logger.success(f"✅ Response [{request.thread_id}]: {ai_response[:80]}…")

        return ChatResponse(
            response=ai_response,
            thread_id=request.thread_id,
            intent=result.get("intent"),
            document_result=result.get("document_result"),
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
        host=COMPASS_AI_HOST,
        port=COMPASS_AI_PORT,
        reload=True,
        log_level="info",
    )
