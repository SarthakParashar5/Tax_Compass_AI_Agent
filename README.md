# 🧭 Tax Compass — LangGraph AI Agent

> Production-grade Australian Tax AI Agent built with **LangGraph + Claude Opus + FastAPI**
> Replaces Microsoft Copilot Studio for the Tax Compass platform.

---

## 📋 Table of Contents

- [Architecture](#-architecture)
- [Quick Start (Docker — Recommended)](#-quick-start-docker--recommended)
- [Quick Start (Local Development)](#-quick-start-local-development)
- [API Endpoints](#-api-endpoints)
- [NestJS Backend Integration Guide](#-nestjs-backend-integration-guide)
- [Environment Variables Reference](#-environment-variables-reference)
- [Project Structure](#-project-structure)
- [Testing the Agent](#-testing-the-agent)
- [Troubleshooting](#-troubleshooting)

---

## 🏗️ Architecture

```
Next.js Frontend (Compass AI Chat UI)
          │
          ▼
NestJS Backend (API Gateway + Auth + Payment)
          │  HTTP calls to AI Agent
          ▼
┌─────────────────────────────────────────────┐
│       Compass AI Agent (THIS SERVICE)       │
│                                             │
│  FastAPI Server (/compass/*)                │
│         │                                   │
│         ▼                                   │
│  Intent Router (7 Topics)                   │
│    ┌────┼────┬────────┬──────────┐          │
│    ▼    ▼    ▼        ▼          ▼          │
│  Trust  GST  Personal Business  General     │
│  Node   Node Tax Node Tax Node  Retrieval   │
│    └────┴────┴────────┴──────────┘          │
│         │                                   │
│         ▼                                   │
│  Reasoning Node (Claude Opus)               │
│    ┌────┴────┐                              │
│    ▼         ▼                              │
│  Tools     END                              │
│  (PDF,                                      │
│  Payment)                                   │
│    │                                        │
│    └──► back to Reasoning (tool loop)       │
│                                             │
│  Qdrant Cloud (Tax Legislation Knowledge)   │
└─────────────────────────────────────────────┘
```

---

## 🐳 Quick Start (Docker — Recommended)

This is the **easiest way** to run the AI Agent. You only need Docker installed.

### Step 1: Clone the repo

```bash
git clone <repo-url>
cd AI_Agent
```

### Step 2: Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and fill in your API keys:

| Variable | Where to get it |
|---|---|
| `ANTHROPIC_API_KEY` | [Anthropic Console](https://console.anthropic.com/settings/keys) |
| `QDRANT_URL` | [Qdrant Cloud](https://cloud.qdrant.io) → Cluster URL |
| `QDRANT_API_KEY` | [Qdrant Cloud](https://cloud.qdrant.io) → Cluster → API Keys |
| `LANGCHAIN_API_KEY` | [LangSmith](https://smith.langchain.com) → Settings → API Keys *(optional)* |

### Step 3: Run with Docker Compose

```bash
docker compose up --build
```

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

**That's it!** 🎉 The agent is now running at `http://localhost:8000`.

---

## 💻 Quick Start (Local Development)

If you prefer running without Docker (for debugging, breakpoints, etc.):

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

---

## 🔗 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/compass/health` | Health check for load balancers |
| `POST` | `/compass/conversation` | Start new session → returns `thread_id` |
| `POST` | `/compass/chat` | Send message → returns AI response |

### `POST /compass/conversation`

Start a new conversation session. Returns a `thread_id` that must be included in all subsequent chat calls.

**Request Body** (optional):
```json
{
  "session_mode": "compass_ai"   // "compass_ai" | "research" | "order_document"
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

| Mode | Description | Confidence Headers? |
|------|-------------|---------------------|
| `compass_ai` | Regular chat (default) | ❌ No |
| `research` | Deep research with citations | ✅ Yes |
| `order_document` | Trust/SMSF document intake workflow | ❌ No |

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
  // Points to the AI Agent container
  private readonly agentUrl = process.env.AI_AGENT_URL || 'http://localhost:8000';

  constructor(private readonly httpService: HttpService) {}

  /**
   * Start a new conversation session
   */
  async startConversation(sessionMode: string = 'compass_ai') {
    try {
      const { data } = await firstValueFrom(
        this.httpService.post(`${this.agentUrl}/compass/conversation`, {
          session_mode: sessionMode,
        }),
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
        this.httpService.post(`${this.agentUrl}/compass/chat`, {
          message,
          thread_id: threadId,
          session_mode: sessionMode,
          user_info: userInfo || {},
        }),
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

#### 3. Add `AI_AGENT_URL` to your NestJS `.env`

```env
# When running locally (AI Agent on same machine)
AI_AGENT_URL=http://localhost:8000

# When both run in Docker on the same network
AI_AGENT_URL=http://compass-ai-agent:8000

# When deployed to AWS ECS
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

networks:
  compass-network:
    driver: bridge
```

---

## 📝 Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | ✅ Yes | — | Anthropic API key for Claude |
| `CLAUDE_MODEL` | No | `claude-opus-4-20250514` | Claude model to use |
| `NESTJS_BACKEND_URL` | No | `http://localhost:3000` | NestJS backend URL (for tool callbacks) |
| `TAX_COMPASS_HOST` | No | `0.0.0.0` | FastAPI listen host |
| `TAX_COMPASS_PORT` | No | `8000` | FastAPI listen port |
| `QDRANT_URL` | ✅ Yes | `http://localhost:6333` | Qdrant cluster URL |
| `QDRANT_API_KEY` | ✅ Yes | — | Qdrant API key |
| `QDRANT_COLLECTION_NAME` | No | `compass_ai_knowledge` | Qdrant collection name |
| `EMBEDDING_MODEL` | No | `all-MiniLM-L6-v2` | HuggingFace embedding model |
| `PDF_STORAGE_DIR` | No | `./generated_pdfs` | Directory for generated PDFs |
| `FRONTEND_ORIGIN` | No | `http://localhost:3001` | CORS allowed origin |
| `LANGCHAIN_TRACING_V2` | No | `true` | Enable LangSmith tracing |
| `LANGCHAIN_API_KEY` | No | — | LangSmith API key |
| `LANGCHAIN_PROJECT` | No | `Tax Compass AI Agent` | LangSmith project name |

---

## 📁 Project Structure

```
AI_Agent/
├── app/
│   ├── main.py                 # FastAPI server (entry point)
│   ├── config.py               # Environment configuration
│   │
│   ├── agent/
│   │   ├── graph.py            # LangGraph orchestrator
│   │   ├── router.py           # Intent detection (7 topics)
│   │   ├── state.py            # Agent state schema
│   │   └── prompts.py          # System prompts
│   │
│   ├── nodes/
│   │   ├── reasoning_node.py   # Claude LLM node (brain)
│   │   ├── retrieval_node.py   # General + topic-specific RAG
│   │   ├── deduction_node.py   # Deduction-specific retrieval
│   │   ├── trust_doc_node.py   # Trust document workflow
│   │   ├── smsf_doc_node.py    # SMSF document workflow
│   │   └── payment_node.py     # Payment flow handler
│   │
│   ├── tools/
│   │   ├── pdf_tool.py         # PDF generation tools
│   │   ├── payment_tool.py     # Payment verification tools
│   │   └── nestjs_client.py    # HTTP client for NestJS backend
│   │
│   ├── vectorstore/
│   │   ├── embeddings.py       # HuggingFace embedding model
│   │   └── retriever.py        # Qdrant retriever + knowledge ingestion
│   │
│   └── schemas/
│       ├── request_models.py   # Pydantic request schemas
│       └── response_models.py  # Pydantic response schemas
│
├── knowledge_sources/          # .txt files for RAG knowledge base
├── generated_pdfs/             # Generated PDF documents
├── .env.example                # Template environment file
├── .env                        # Your actual env (git-ignored)
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Container image
├── docker-compose.yml          # One-command setup
├── .dockerignore               # Docker build exclusions
└── README.md                   # This file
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
  -d '{"session_mode": "compass_ai"}'

# 3. Send a message (use the thread_id from step 2)
curl -X POST http://localhost:8000/compass/chat \
  -H "Content-Type: application/json" \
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
$conv = Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8000/compass/conversation" `
  -ContentType "application/json" `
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
  -Body $body
```

### Using Swagger UI

Open `http://localhost:8000/docs` in your browser for interactive API testing.

---

## ❓ Troubleshooting

| Issue | Solution |
|-------|----------|
| `ANTHROPIC_API_KEY is not set` | Check your `.env` file has the correct key |
| `Qdrant connection timeout` | Verify `QDRANT_URL` and `QDRANT_API_KEY` in `.env` |
| Port 8000 already in use | Change `TAX_COMPASS_PORT` in `.env` or stop the conflicting service |
| Docker build fails on `sentence-transformers` | This is expected to take 2–5 min on first build (downloads ML models) |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` again |
| CORS errors from frontend | Add your frontend URL to `FRONTEND_ORIGIN` in `.env` |

---

## 📄 License

Proprietary — Pharynx AI Technologies
