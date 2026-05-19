# 🧭 Tax Compass — AI Agent

> **Production-grade Australian Tax AI Agent** built with **LangGraph + Claude Sonnet + FastAPI + CRAG** for the [Tax Compass](https://tax.compass.deepmindz.co) platform.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green.svg)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.4+-purple.svg)](https://github.com/langchain-ai/langgraph)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com)

---

## 📋 Table of Contents

- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [CRAG Pipeline](#-crag-corrective-rag-pipeline)
- [Quick Start (Docker — Recommended)](#-quick-start-docker--recommended)
- [Quick Start (Local Development)](#-quick-start-local-development)
- [API Endpoints](#-api-endpoints)
- [NestJS Backend Integration Guide](#-nestjs-backend-integration-guide)
- [Environment Variables Reference](#-environment-variables-reference)
- [Project Structure](#-project-structure)
- [Testing the Agent](#-testing-the-agent)
- [Streamlit UI (Dev Testing)](#-streamlit-ui-dev-testing)
- [Troubleshooting](#-troubleshooting)
- [License](#-license)

---

## ✨ Key Features

| Feature                              | Description                                                                                                                                                 |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **🧠 CRAG Architecture**       | Corrective Retrieval-Augmented Generation — grades retrieved docs, refines queries, and falls back to web search automatically                             |
| **🔀 7-Topic Intent Router**   | Keyword-based intent detection mirroring Copilot Studio topics (Personal Tax, Business Tax, Tax Planning, Trust Docs, SMSF Docs, Platform Support, General) |
| **📄 PDF Document Generation** | Generates Trust Deeds (Family, Discretionary, Unit, Hybrid) and SMSF documents with professional formatting via ReportLab                                   |
| **💳 Payment Verification**    | Integrates with NestJS backend for document unlock & payment workflows                                                                                      |
| **🔍 Web Search Fallback**     | Tavily-powered authoritative web search when knowledge base retrieval fails                                                                                 |
| **🗂️ Redis Persistence**     | Conversation memory persisted via Redis (with in-memory fallback for dev)                                                                                   |
| **☁️ S3 PDF Storage**        | Optional AWS S3 storage for generated PDFs (with local fallback)                                                                                            |
| **🔐 API Key Authentication**  | `X-API-Key` header-based auth middleware (toggle via `AUTH_ENABLED`)                                                                                    |
| **🆔 Request ID Tracking**     | `X-Request-ID` header for end-to-end request tracing                                                                                                      |
| **⏱️ Rate Limiting**         | Configurable per-endpoint rate limits via SlowAPI                                                                                                           |
| **📊 Prometheus Metrics**      | `/metrics` endpoint for Grafana/Prometheus monitoring                                                                                                     |
| **🔄 LLM Retry Logic**         | Automatic retry with exponential backoff for Anthropic API calls via Tenacity                                                                               |
| **📡 LangSmith Tracing**       | Full observability with LangSmith (optional)                                                                                                                |
| **🐳 Docker Ready**            | Single `docker compose up` with Redis included                                                                                                            |

---

## 🏗️ Architecture

```
Next.js Frontend (Compass AI Chat UI)
          │
          ▼
NestJS Backend (API Gateway + Auth + Payment)
          │  HTTP calls to AI Agent
          ▼
┌──────────────────────────────────────────────────────┐
│           Compass AI Agent (THIS SERVICE)            │
│                                                      │
│  FastAPI Server (/compass/*)                         │
│  ├── Middleware: Request ID → API Key Auth → CORS    │
│  ├── Rate Limiting (SlowAPI)                         │
│  └── Prometheus Metrics (/metrics)                   │
│         │                                            │
│         ▼                                            │
│  Intent Router (7 Topics)                            │
│    ┌────┼────┬────────┬──────────┐                   │
│    ▼    ▼    ▼        ▼          ▼                   │
│  Trust  GST  Personal Business  General              │
│  Node   Node Tax Node Tax Node  Retrieval            │
│    └────┴────┴────────┴──────────┘                   │
│         │                                            │
│         ▼                                            │
│  ┌─── CRAG Pipeline ────────────────────────┐        │
│  │  Relevance Grader (Claude)               │        │
│  │    ├── relevant/partial → Reasoning      │        │
│  │    ├── irrelevant → Query Refiner (1x)   │        │
│  │    └── still irrelevant → Web Search     │        │
│  └──────────────────────────────────────────┘        │
│         │                                            │
│         ▼                                            │
│  Reasoning Node (Claude Sonnet 4)                    │
│    ┌────┴────┐                                       │
│    ▼         ▼                                       │
│  Tools     END                                       │
│  (PDF, Payment)                                      │
│    │                                                 │
│    └──► back to Reasoning (tool loop)                │
│                                                      │
│  Qdrant Cloud (Tax Legislation Knowledge Base)       │
│  Redis (Persistent Conversation Memory)              │
│  S3 (PDF Storage — optional)                         │
└──────────────────────────────────────────────────────┘
```

---

## 🔄 CRAG (Corrective RAG) Pipeline

The agent implements a **Corrective Retrieval-Augmented Generation** pipeline that ensures high-quality, reliable responses:

```
User Query
    │
    ▼
Intent Router → Topic-specific RAG Retrieval (Qdrant)
    │
    ▼
Relevance Grader (Claude evaluates each retrieved document)
    │
    ├── ✅ "relevant" / "partial"  →  Proceed to Reasoning Node
    │
    ├── ❌ "irrelevant" + NOT refined yet
    │       └── Query Refiner (rewrites query) → Re-retrieve (1 retry)
    │
    └── ❌ "irrelevant" + already refined
            └── Web Search (Tavily — authoritative Australian tax sources)
                    └── Proceed to Reasoning Node
```

**Key benefits:**

- **Self-correcting** — bad retrievals are caught and fixed automatically
- **Query refinement** — unclear queries are rewritten for better retrieval
- **Web fallback** — ensures answers even when knowledge base gaps exist
- **Single retry limit** — prevents infinite loops

---

## 🐳 Quick Start (Docker — Recommended)

The **easiest way** to run the AI Agent. Includes Redis for conversation persistence.

### Step 1: Clone the repo

```bash
git clone https://github.com/tax-compass/tax-compass-agent.git
cd tax-compass-agent
git checkout ai-agent
```

### Step 2: Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and fill in your API keys:

| Variable              | Required       | Where to get it                                               |
| --------------------- | -------------- | ------------------------------------------------------------- |
| `ANTHROPIC_API_KEY` | ✅             | [Anthropic Console](https://console.anthropic.com/settings/keys) |
| `QDRANT_URL`        | ✅             | [Qdrant Cloud](https://cloud.qdrant.io) → Cluster URL           |
| `QDRANT_API_KEY`    | ✅             | [Qdrant Cloud](https://cloud.qdrant.io) → Cluster → API Keys   |
| `TAVILY_API_KEY`    | ⚡ Recommended | [Tavily](https://tavily.com) → Dashboard → API Keys            |
| `LANGCHAIN_API_KEY` | Optional       | [LangSmith](https://smith.langchain.com) → Settings → API Keys |

### Step 3: Run with Docker Compose

```bash
docker compose up --build
```

This starts:

- 🤖 **Compass AI Agent** on `http://localhost:8000`
- 🗂️ **Redis** on `localhost:6379` (persistent conversation memory)

### Step 4: Verify it's running

```bash
curl http://localhost:8000/compass/health
```

Expected response:

```json
{
  "status": "healthy",
  "service": "Tax Compass AI Agent"
}
```

**That's it!** 🎉

---

## 💻 Quick Start (Local Development)

For debugging, breakpoints, and rapid iteration (without Docker):

### 1. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your API keys (see table above)
```

### 4. Run the agent

```bash
python -m app.main
```

Server starts at: `http://localhost:8000`

> **Note:** Without Redis, conversations use in-memory storage and are lost on restart. Set `REDIS_URL` for persistence.

---

## 🔗 API Endpoints

| Method   | Endpoint                                   | Auth | Rate Limit | Description                                |
| -------- | ------------------------------------------ | ---- | ---------- | ------------------------------------------ |
| `GET`  | `/compass/health`                        | ❌   | 60/min     | Health check for load balancers            |
| `POST` | `/compass/conversation`                  | ✅   | 60/min     | Start new session → returns `thread_id` |
| `POST` | `/compass/chat`                          | ✅   | 20/min     | Send message → returns AI response        |
| `GET`  | `/compass/documents/download/{filename}` | ✅   | 60/min     | Download a generated PDF                   |
| `GET`  | `/metrics`                               | ❌   | —         | Prometheus metrics                         |
| `GET`  | `/docs`                                  | ❌   | —         | Swagger UI (interactive API testing)       |

### `POST /compass/conversation`

Start a new conversation session. Returns a `thread_id` that must be included in all subsequent chat calls.

**Request Body** (optional):

```json
{
  "session_mode": "compass_ai"
}
```

**Response:**

```json
{
  "thread_id": "thread_a1b2c3d4e5f6",
  "session_mode": "compass_ai",
  "welcome_message": "👋 Hello! I'm Compass AI...",
  "deep_research_enabled": true
}
```

### `POST /compass/chat`

Send a message and receive the AI response.

**Request Body:**

```json
{
  "message": "What deductions can I claim for working from home?",
  "thread_id": "thread_a1b2c3d4e5f6",
  "session_mode": "compass_ai",
  "user_info": {
    "userId": "user_123",
    "name": "John Doe",
    "role": "individual"
  }
}
```

**Response:**

```json
{
  "query": "What deductions can I claim for working from home?",
  "response": "## Work From Home Deductions\n\nYou can claim deductions using...",
  "thread_id": "thread_a1b2c3d4e5f6",
  "session_mode": "compass_ai",
  "intent": "personal_tax",
  "topic": "Personal Tax",
  "confidence": null,
  "research_depth": null,
  "document_result": null,
  "sources": [
    {
      "source": "ATO",
      "topic": "personal_tax",
      "relevance_score": 92.5,
      "type": "authoritative",
      "snippet": "If you work from home, you can claim deductions using the revised fixed rate method..."
    }
  ],
  "response_time_ms": 3420
}
```

### Session Modes

| Mode               | Description                                      | Confidence Headers? |
| ------------------ | ------------------------------------------------ | ------------------- |
| `compass_ai`     | Regular chat (default)                           | ❌ No               |
| `research`       | Deep research with citations & confidence scores | ✅ Yes              |
| `order_document` | Trust/SMSF document intake workflow              | ❌ No               |

### Response Headers

| Header           | Description                           |
| ---------------- | ------------------------------------- |
| `X-Request-ID` | Unique request identifier for tracing |

---

## 🔌 NestJS Backend Integration Guide

### How to call the AI Agent from NestJS

The AI Agent runs as a **separate microservice**. Your NestJS backend communicates with it via HTTP.

#### 1. Install HTTP module (if not already)

```bash
npm install @nestjs/axios axios
```

#### 2. Create the AI Agent service

```typescript
// src/compass-ai/compass-ai.service.ts

import { Injectable, HttpException, HttpStatus } from '@nestjs/common';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';

@Injectable()
export class CompassAiService {
  private readonly agentUrl = process.env.AI_AGENT_URL || 'http://localhost:8000';
  private readonly apiKey = process.env.AI_AGENT_API_KEY || '';

  constructor(private readonly httpService: HttpService) {}

  private getHeaders() {
    return {
      'Content-Type': 'application/json',
      ...(this.apiKey && { 'X-API-Key': this.apiKey }),
    };
  }

  /**
   * Start a new conversation session
   */
  async startConversation(sessionMode: string = 'compass_ai') {
    try {
      const { data } = await firstValueFrom(
        this.httpService.post(
          `${this.agentUrl}/compass/conversation`,
          { session_mode: sessionMode },
          { headers: this.getHeaders() },
        ),
      );
      return data;
    } catch (error) {
      throw new HttpException(
        'AI Agent unavailable',
        HttpStatus.SERVICE_UNAVAILABLE,
      );
    }
  }

  /**
   * Send a chat message to the AI Agent
   */
  async chat(
    message: string,
    threadId: string,
    sessionMode: string = 'compass_ai',
    userInfo?: Record<string, any>,
  ) {
    try {
      const { data } = await firstValueFrom(
        this.httpService.post(
          `${this.agentUrl}/compass/chat`,
          {
            message,
            thread_id: threadId,
            session_mode: sessionMode,
            user_info: userInfo || {},
          },
          { headers: this.getHeaders() },
        ),
      );
      return data;
    } catch (error) {
      throw new HttpException(
        `AI Agent error: ${error.message}`,
        HttpStatus.INTERNAL_SERVER_ERROR,
      );
    }
  }

  /**
   * Health check — verify the AI Agent is running
   */
  async healthCheck() {
    try {
      const { data } = await firstValueFrom(
        this.httpService.get(`${this.agentUrl}/compass/health`),
      );
      return data;
    } catch {
      return { status: 'unhealthy', service: 'AI Agent unreachable' };
    }
  }
}
```

#### 3. Add environment variables to your NestJS `.env`

```env
# When running locally (AI Agent on same machine)
AI_AGENT_URL=http://localhost:8000
AI_AGENT_API_KEY=your-secret-key

# When both run in Docker on the same network
AI_AGENT_URL=http://compass-ai-agent:8000

# When deployed to production
AI_AGENT_URL=http://compass-ai-agent.internal:8000
```

#### 4. Network configuration for Docker

If both NestJS and the AI Agent run in Docker, add them to the same network:

```yaml
# In your NestJS docker-compose.yml, add:
services:
  nestjs-backend:
    # ... your existing config ...
    environment:
      - AI_AGENT_URL=http://compass-ai-agent:8000
      - AI_AGENT_API_KEY=${API_SECRET_KEY}
    networks:
      - compass-network

  compass-ai-agent:
    build:
      context: ./AI_Agent
      dockerfile: Dockerfile
    env_file:
      - ./AI_Agent/.env
    ports:
      - "8000:8000"
    volumes:
      - ./AI_Agent/generated_pdfs:/app/generated_pdfs
      - ./AI_Agent/knowledge_sources:/app/knowledge_sources:ro
    networks:
      - compass-network

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    networks:
      - compass-network

networks:
  compass-network:
    driver: bridge

volumes:
  redis_data:
```

---

## 📝 Environment Variables Reference

### Required

| Variable              | Default                   | Description                  |
| --------------------- | ------------------------- | ---------------------------- |
| `ANTHROPIC_API_KEY` | —                        | Anthropic API key for Claude |
| `QDRANT_URL`        | `http://localhost:6333` | Qdrant Cloud cluster URL     |
| `QDRANT_API_KEY`    | —                        | Qdrant API key               |

### LLM Configuration

| Variable              | Default               | Description                             |
| --------------------- | --------------------- | --------------------------------------- |
| `CLAUDE_MODEL`      | `claude-sonnet-4-6` | Claude model for reasoning              |
| `CRAG_GRADER_MODEL` | `claude-sonnet-4-6` | Claude model for CRAG relevance grading |

### Server

| Variable             | Default                   | Description         |
| -------------------- | ------------------------- | ------------------- |
| `TAX_COMPASS_HOST` | `0.0.0.0`               | FastAPI listen host |
| `TAX_COMPASS_PORT` | `8000`                  | FastAPI listen port |
| `FRONTEND_ORIGIN`  | `http://localhost:3001` | CORS allowed origin |

### Production Hardening

| Variable               | Default       | Description                                  |
| ---------------------- | ------------- | -------------------------------------------- |
| `AUTH_ENABLED`       | `false`     | Enable API key authentication                |
| `API_SECRET_KEY`     | —            | API key for `X-API-Key` header auth        |
| `REDIS_URL`          | —            | Redis URL for persistent conversation memory |
| `RATE_LIMIT_CHAT`    | `20/minute` | Rate limit for `/compass/chat`             |
| `RATE_LIMIT_GENERAL` | `60/minute` | Rate limit for other endpoints               |

### Storage

| Variable                | Default              | Description                          |
| ----------------------- | -------------------- | ------------------------------------ |
| `PDF_STORAGE_DIR`     | `./generated_pdfs` | Local directory for generated PDFs   |
| `S3_BUCKET_NAME`      | —                   | S3 bucket for PDF storage (optional) |
| `S3_REGION`           | `ap-southeast-2`   | AWS S3 region                        |
| `S3_PDF_PREFIX`       | `generated-pdfs/`  | S3 key prefix for PDFs               |
| `S3_PRESIGNED_EXPIRY` | `3600`             | Pre-signed URL expiry (seconds)      |

### CRAG / Web Search

| Variable           | Default | Description                            |
| ------------------ | ------- | -------------------------------------- |
| `TAVILY_API_KEY` | —      | Tavily API key for web search fallback |

### Vector Store

| Variable                   | Default                  | Description                 |
| -------------------------- | ------------------------ | --------------------------- |
| `QDRANT_COLLECTION_NAME` | `compass_ai_knowledge` | Qdrant collection name      |
| `EMBEDDING_MODEL`        | `all-MiniLM-L6-v2`     | HuggingFace embedding model |

### Integration

| Variable               | Default                   | Description                             |
| ---------------------- | ------------------------- | --------------------------------------- |
| `NESTJS_BACKEND_URL` | `http://localhost:3000` | NestJS backend URL (for tool callbacks) |

### Observability

| Variable                 | Default                  | Description              |
| ------------------------ | ------------------------ | ------------------------ |
| `LANGCHAIN_TRACING_V2` | `true`                 | Enable LangSmith tracing |
| `LANGCHAIN_API_KEY`    | —                       | LangSmith API key        |
| `LANGCHAIN_PROJECT`    | `Tax Compass AI Agent` | LangSmith project name   |

---

## 📁 Project Structure

```
AI_Agent/
├── app/
│   ├── main.py                    # FastAPI server (entry point)
│   ├── config.py                  # Central configuration (all env vars)
│   │
│   ├── agent/
│   │   ├── graph.py               # LangGraph orchestrator (CRAG enhanced)
│   │   ├── router.py              # Intent detection (7 topics)
│   │   ├── state.py               # Agent state schema (TypedDict)
│   │   └── prompts.py             # System prompts & instructions
│   │
│   ├── nodes/
│   │   ├── reasoning_node.py      # Claude LLM reasoning (brain) + retry logic
│   │   ├── retrieval_node.py      # General + topic-specific RAG retrieval
│   │   ├── deduction_node.py      # Platform support / deductions retrieval
│   │   ├── grader_node.py         # CRAG relevance grader (per-document)
│   │   ├── query_refiner_node.py  # CRAG query rewriting
│   │   ├── web_search_node.py     # Tavily web search fallback
│   │   ├── trust_doc_node.py      # Trust document intake workflow
│   │   ├── smsf_doc_node.py       # SMSF document intake workflow
│   │   └── payment_node.py        # Payment flow handler
│   │
│   ├── tools/
│   │   ├── pdf_tool.py            # PDF generation tools (LangGraph tools)
│   │   ├── pdf_base.py            # PDF base template & styling (ReportLab)
│   │   ├── trust_deed_generator.py # Trust deed PDF generation
│   │   ├── smsf_deed_generator.py # SMSF document PDF generation
│   │   ├── local_pdf_generator.py # Local PDF generation fallback
│   │   ├── pdf_storage.py         # S3 + local PDF storage handler
│   │   ├── payment_tool.py        # Payment verification tools
│   │   └── nestjs_client.py       # HTTP client for NestJS backend
│   │
│   ├── vectorstore/
│   │   ├── embeddings.py          # HuggingFace embedding model
│   │   └── retriever.py           # Qdrant retriever + knowledge ingestion
│   │
│   ├── middleware/
│   │   ├── auth.py                # API Key authentication middleware
│   │   └── request_id.py          # Request ID tracking middleware
│   │
│   └── schemas/
│       ├── request_models.py      # Pydantic request schemas
│       └── response_models.py     # Pydantic response schemas
│
├── knowledge_sources/             # .txt files for RAG knowledge base
├── generated_pdfs/                # Generated PDF documents (runtime)
├── streamlit_app.py               # Streamlit UI for dev/testing
├── view_history.py                # Conversation history viewer utility
├── .env.example                   # Template environment file
├── requirements.txt               # Python dependencies
├── Dockerfile                     # Container image (Python 3.12-slim)
├── docker-compose.yml             # Docker Compose (Agent + Redis)
├── .dockerignore                  # Docker build exclusions
├── .gitignore                     # Git exclusions
└── README.md                      # This file
```

---

## 🧪 Testing the Agent

### Using curl (Linux/Mac)

```bash
# 1. Health check
curl http://localhost:8000/compass/health

# 2. Start a conversation
curl -X POST http://localhost:8000/compass/conversation \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-key" \
  -d '{"session_mode": "compass_ai"}'

# 3. Send a message (use the thread_id from step 2)
curl -X POST http://localhost:8000/compass/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-key" \
  -d '{
    "message": "What deductions can I claim for working from home?",
    "thread_id": "thread_a1b2c3d4e5f6",
    "session_mode": "compass_ai"
  }'
```

### Using PowerShell (Windows)

```powershell
# 1. Health check
Invoke-RestMethod -Uri "http://localhost:8000/compass/health"

# 2. Start a conversation
$headers = @{ "X-API-Key" = "your-secret-key" }
$conv = Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8000/compass/conversation" `
  -ContentType "application/json" `
  -Headers $headers `
  -Body '{"session_mode": "compass_ai"}'
$conv.thread_id

# 3. Send a message
$body = @{
  message      = "What deductions can I claim?"
  thread_id    = $conv.thread_id
  session_mode = "compass_ai"
} | ConvertTo-Json

Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8000/compass/chat" `
  -ContentType "application/json" `
  -Headers $headers `
  -Body $body
```

### Using Swagger UI

Open `http://localhost:8000/docs` in your browser for interactive API testing.

> **Note:** If `AUTH_ENABLED=false` (default for dev), you can skip the `X-API-Key` header.

---

## 🎨 Streamlit UI (Dev Testing)

A built-in Streamlit interface is included for quick testing without setting up the frontend:

```bash
streamlit run streamlit_app.py
```

Opens at `http://localhost:8501` — supports all 3 session modes (Compass AI, Research, Order Document).

---

## ❓ Troubleshooting

| Issue                                           | Solution                                                                                       |
| ----------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `ANTHROPIC_API_KEY is not set`                | Check your `.env` file has the correct key                                                   |
| `Qdrant connection timeout`                   | Verify `QDRANT_URL` and `QDRANT_API_KEY` in `.env`                                       |
| `401 Unauthorized`                            | Set `AUTH_ENABLED=false` for dev, or pass correct `X-API-Key` header                       |
| `429 Too Many Requests`                       | Rate limit exceeded — wait or adjust `RATE_LIMIT_CHAT` / `RATE_LIMIT_GENERAL`             |
| Port 8000 already in use                        | Change `TAX_COMPASS_PORT` in `.env` or stop the conflicting service                        |
| Docker build fails on `sentence-transformers` | Expected to take 2–5 min on first build (downloads ML models)                                 |
| `ModuleNotFoundError`                         | Run `pip install -r requirements.txt` again                                                  |
| CORS errors from frontend                       | Add your frontend URL to `FRONTEND_ORIGIN` in `.env`                                       |
| Redis connection refused                        | Ensure Redis is running (`docker compose up redis`) or remove `REDIS_URL` to use in-memory |
| CRAG web search not working                     | Check `TAVILY_API_KEY` is set in `.env`                                                    |
| PDF download returns 404                        | Check `PDF_STORAGE_DIR` exists and has correct permissions                                   |

---

## 📄 License

Proprietary — Pharynx AI Technologies
