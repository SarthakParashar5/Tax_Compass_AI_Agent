# 🧭 Tax Compass — LangGraph Tax Assistant Agent

> Production-grade Australian Tax AI Agent built with **LangGraph + Claude Sonnet + FastAPI**
> Replaces Microsoft Copilot Studio for the Tax Compass platform.

## 🏗️ Architecture

```python
Next.js Frontend (Compass AI Chat UI)
          │
          ▼
NestJS Backend (API Gateway)
          │
          ▼
┌─────────────────────────────────────────────┐
│          Compass AI Agent (THIS SERVICE)     │
│                                             │
│  FastAPI Server (/compass/chat)             │
│         │                                   │
│         ▼                                   │
│  Intent Router (Topics)                     │
│         │                                   │
│    ┌────┼────┬────────┬──────────┐          │
│    ▼    ▼    ▼        ▼          ▼          │
│  Trust  GST  Deduction Payment  General     │
│  Node   Node Node     Node     Retrieval    │
│    │    │    │        │          │           │
│    └────┴────┴────────┴──────────┘          │
│         │                                   │
│         ▼                                   │
│  Reasoning Node (Claude Sonnet)             │
│         │                                   │
│    ┌────┴────┐                              │
│    ▼         ▼                              │
│  Tools     END                              │
│  (PDF,                                      │
│  Payment)                                   │
│    │                                        │
│    └──► back to Reasoning (loop)            │
│                                             │
│  ChromaDB (Tax Legislation Knowledge)       │
└─────────────────────────────────────────────┘
```

## 📁 Project Structure

```python
AI_Agent/
├── app/
│   ├── main.py                 # FastAPI server (Channels/Publish equivalent)
│   ├── config.py               # Environment configuration
│   │
│   ├── agent/
│   │   ├── graph.py            # LangGraph orchestrator (Agent Overview)
│   │   ├── router.py           # Intent detection (Topics equivalent)
│   │   ├── state.py            # Agent state schema
│   │   └── prompts.py          # System prompts (Instructions equivalent)
│   │
│   ├── nodes/
│   │   ├── reasoning_node.py   # Claude Sonnet LLM node
│   │   ├── retrieval_node.py   # General RAG retrieval
│   │   ├── gst_node.py         # GST-specific retrieval
│   │   ├── deduction_node.py   # Deduction-specific retrieval
│   │   ├── trust_doc_node.py   # Trust document retrieval
│   │   └── payment_node.py     # Payment flow handler
│   │
│   ├── tools/
│   │   ├── pdf_tool.py         # PDF generation tools (REST API Tools)
│   │   ├── payment_tool.py     # Payment verification tools
│   │   └── nestjs_client.py    # HTTP client for NestJS backend
│   │
│   ├── vectorstore/
│   │   ├── embeddings.py       # HuggingFace embedding model
│   │   └── retriever.py        # ChromaDB retriever (Knowledge equivalent)
│   │
│   └── schemas/
│       ├── request_models.py   # Pydantic request schemas
│       └── response_models.py  # Pydantic response schemas
│
├── .env                        # Environment variables
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Docker containerisation
└── README.md                   # This file
```

## 🚀 Quick Start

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

Edit `.env` and set your `ANTHROPIC_API_KEY`:

```env
ANTHROPIC_API_KEY=sk-ant-xxxxx
NESTJS_BACKEND_URL=http://localhost:3000
```

### 4. Run the agent

```bash
python -m app.main
```

Server starts at: `http://localhost:8000`

### 5. Test it

```bash
# Start a conversation
curl -X POST http://localhost:8000/compass/conversation

# Send a message
curl -X POST http://localhost:8000/compass/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What deductions can I claim?", "thread_id": "thread_abc123"}'
```

## 🔗 API Endpoints

| Method   | Endpoint                  | Description                                |
| -------- | ------------------------- | ------------------------------------------ |
| `GET`  | `/compass/health`       | Health check                               |
| `POST` | `/compass/conversation` | Start new session → returns `thread_id` |
| `POST` | `/compass/chat`         | Send message → returns AI response        |

## 🧩 Copilot Studio → LangGraph Mapping

| Copilot Studio   | LangGraph Equivalent                        |
| ---------------- | ------------------------------------------- |
| Instructions     | `app/agent/prompts.py`                    |
| Knowledge        | `app/vectorstore/retriever.py` + ChromaDB |
| Topics           | `app/agent/router.py`                     |
| Tools (REST API) | `app/tools/pdf_tool.py`                   |
| Flows            | Graph edges in `app/agent/graph.py`       |
| Channels         | FastAPI endpoints in `app/main.py`        |
| Memory           | `MemorySaver` checkpointer                |

## 🐳 Docker

```bash
docker build -t compass-ai-agent .
docker run -p 8000:8000 --env-file .env compass-ai-agent
```

## 📄 License

Proprietary — Pharynx AI Technologies
