"""
Tax Compass — LangGraph Agent Orchestrator (CRAG Enhanced)

The main graph — equivalent to the Copilot Studio agent engine.
Replaces the entire Copilot Studio "Overview" page.

Wires together:
- Intent Router       → 7 Copilot Studio Topics
- Topic-specific Nodes → Knowledge retrieval per mode
- CRAG Grader         → Relevance evaluation of retrieved docs
- Query Refiner       → Query rewriting on poor retrieval
- Web Search Fallback → Authoritative web search when KB fails
- Reasoning Node      → Claude Sonnet + Instructions + Tools
- Tool Executor       → PDF generation, payment verification
- Memory              → Conversation session persistence

CRAG Architecture
─────────────────
    START
      │
      ▼
  intent_router  ──(conditional)──►  [topic retrieval nodes]
      │
      ▼
  relevance_grader  ◄── (all topic nodes feed here)
      │
      ├── "relevant" / "partial"   ──► reasoning_node
      │
      ├── "irrelevant" + NOT refined ──► query_refiner ──► re-retrieve ──► grader (loop once)
      │
      └── "irrelevant" + refined     ──► web_search_node ──► reasoning_node
      │
  reasoning_node
      │
      ├── has tool_calls? ──► tool_executor ──► reasoning_node (loop)
      │
      └── no tool_calls ──► END
"""

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode
from langchain_core.messages import AIMessage
from loguru import logger

from app.config import REDIS_URL

from app.agent.state import AgentState
from app.agent.router import intent_detection_node, route_by_intent
from app.nodes.reasoning_node import reasoning_node, ALL_TOOLS
from app.nodes.retrieval_node import (
    general_retrieval_node,
    personal_tax_node,
    business_tax_node,
    tax_planning_node,
)
from app.nodes.trust_doc_node import trust_documents_node
from app.nodes.smsf_doc_node import smsf_documents_node
from app.nodes.grader_node import relevance_grader_node
from app.nodes.query_refiner_node import query_refiner_node
from app.nodes.web_search_node import web_search_node

from app.nodes.deduction_node import platform_support_node
from app.nodes.payment_node import payment_node


def _should_continue(state: dict) -> str:
    """
    Check if the last AI message contains tool calls.
    If yes → route to tool_executor (loop back).
    If no  → route to END.
    """
    messages = state.get("messages", [])
    if not messages:
        return "end"

    last_message = messages[-1]

    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        logger.info(
            f"🔧 Tool calls detected: "
            f"{[tc['name'] for tc in last_message.tool_calls]}"
        )
        return "tools"

    return "end"


def _route_after_grading(state: dict) -> str:
    """
    CRAG conditional routing after relevance grading.

    Decision logic:
    - "relevant" or "partial" → proceed to reasoning (context is usable)
    - "irrelevant" + query NOT refined yet → try query refinement first
    - "irrelevant" + query already refined → fall back to web search
    """
    grade = state.get("retrieval_grade", "relevant")
    query_refined = state.get("query_refined", False)

    if grade in ("relevant", "partial"):
        logger.info(f"📊 CRAG routing: grade={grade} → reasoning_node")
        return "proceed_to_reasoning"

    # Grade is "irrelevant"
    if not query_refined:
        logger.info("📊 CRAG routing: irrelevant + not refined → query_refiner_node")
        return "refine_query"
    else:
        logger.info("📊 CRAG routing: irrelevant + already refined → web_search_node")
        return "web_search"


def _route_after_refinement(state: dict) -> str:
    """
    After query refinement, route back to the appropriate
    retrieval node based on the detected intent.

    This re-uses the intent to pick the correct topic-specific
    retrieval node for the retry attempt.
    """
    intent = state.get("intent", "general_chat")

    routing_map = {
        "personal_tax": "personal_tax_node",
        "business_tax": "business_tax_node",
        "tax_planning": "tax_planning_node",
        "trust_documents_order": "trust_documents_node",
        "smsf_documents_order": "smsf_documents_node",
        "platform_support": "platform_support_node",
        "general_chat": "general_retrieval_node",
    }

    target = routing_map.get(intent, "general_retrieval_node")
    logger.info(f"🔄 CRAG re-retrieval → {target}")
    return target


def build_compass_graph():
    """
    Build and compile the full Compass AI agent graph with CRAG.

    Maps the 7 Copilot Studio topics + general fallback:
    1. Personal Tax        → personal_tax_node
    2. Business Tax        → business_tax_node
    3. Tax Planning        → tax_planning_node
    4. Trust Documents Order → trust_documents_node
    5. SMSF Documents Order → smsf_documents_node
    6. Platform Support    → platform_support_node
    7. General (fallback)  → general_retrieval_node

    CRAG Enhancement:
    - relevance_grader_node grades retrieved docs
    - query_refiner_node rewrites poor queries (max 1 retry)
    - web_search_node falls back to authoritative web sources

    Returns
    -------
    CompiledGraph
        The compiled LangGraph with memory checkpointer.
    """
    logger.info("🏗️  Building Compass AI agent graph (CRAG enhanced)…")

    builder = StateGraph(AgentState)

    # ── Add all nodes ──
    # Router
    builder.add_node("intent_router", intent_detection_node)

    # 7 Topic nodes + general fallback
    builder.add_node("personal_tax_node", personal_tax_node)
    builder.add_node("business_tax_node", business_tax_node)
    builder.add_node("tax_planning_node", tax_planning_node)
    builder.add_node("trust_documents_node", trust_documents_node)
    builder.add_node("smsf_documents_node", smsf_documents_node)
    builder.add_node("platform_support_node", platform_support_node)
    builder.add_node("general_retrieval_node", general_retrieval_node)

    # CRAG nodes
    builder.add_node("relevance_grader", relevance_grader_node)
    builder.add_node("query_refiner", query_refiner_node)
    builder.add_node("web_search", web_search_node)

    # Core reasoning + tool execution
    builder.add_node("reasoning_node", reasoning_node)
    builder.add_node("tool_executor", ToolNode(ALL_TOOLS))

    # ── Entry point ──
    builder.add_edge(START, "intent_router")

    # ── Conditional routing from intent_router ──
    builder.add_conditional_edges(
        "intent_router",
        route_by_intent,
        {
            "personal_tax_node": "personal_tax_node",
            "business_tax_node": "business_tax_node",
            "tax_planning_node": "tax_planning_node",
            "trust_documents_node": "trust_documents_node",
            "smsf_documents_node": "smsf_documents_node",
            "platform_support_node": "platform_support_node",
            "general_retrieval_node": "general_retrieval_node",
        },
    )

    # ── All topic nodes feed into CRAG grader (not directly to reasoning) ──
    builder.add_edge("personal_tax_node", "relevance_grader")
    builder.add_edge("business_tax_node", "relevance_grader")
    builder.add_edge("tax_planning_node", "relevance_grader")
    builder.add_edge("trust_documents_node", "relevance_grader")
    builder.add_edge("smsf_documents_node", "relevance_grader")
    builder.add_edge("platform_support_node", "relevance_grader")
    builder.add_edge("general_retrieval_node", "relevance_grader")

    # ── CRAG conditional routing after grading ──
    builder.add_conditional_edges(
        "relevance_grader",
        _route_after_grading,
        {
            "proceed_to_reasoning": "reasoning_node",
            "refine_query": "query_refiner",
            "web_search": "web_search",
        },
    )

    # ── After query refinement: re-retrieve with refined query ──
    builder.add_conditional_edges(
        "query_refiner",
        _route_after_refinement,
        {
            "personal_tax_node": "personal_tax_node",
            "business_tax_node": "business_tax_node",
            "tax_planning_node": "tax_planning_node",
            "trust_documents_node": "trust_documents_node",
            "smsf_documents_node": "smsf_documents_node",
            "platform_support_node": "platform_support_node",
            "general_retrieval_node": "general_retrieval_node",
        },
    )

    # ── After web search: proceed to reasoning ──
    builder.add_edge("web_search", "reasoning_node")

    # ── After reasoning: check for tool calls or end ──
    builder.add_conditional_edges(
        "reasoning_node",
        _should_continue,
        {
            "tools": "tool_executor",
            "end": END,
        },
    )

    # ── After tool execution: loop back to reasoning ──
    builder.add_edge("tool_executor", "reasoning_node")

    # ── Compile with persistent memory ──
    checkpointer = _get_checkpointer()
    graph = builder.compile(checkpointer=checkpointer)

    logger.success("✅ Compass AI agent graph compiled (CRAG enhanced)")

    return graph


def _get_checkpointer():
    """
    Return a Redis checkpointer if REDIS_URL is configured,
    otherwise fall back to in-memory MemorySaver.

    Redis ensures conversations survive container restarts.
    MemorySaver is fine for dev/testing but loses state on restart.
    """
    if REDIS_URL:
        try:
            from langgraph.checkpoint.redis import AsyncRedisSaver
            saver = AsyncRedisSaver(redis_url=REDIS_URL)
            logger.success(f"🗂️  Using AsyncRedis checkpointer → {REDIS_URL.split('@')[-1] if '@' in REDIS_URL else REDIS_URL}")
            return saver
        except ImportError:
            logger.warning("⚠️  langgraph-checkpoint-redis not installed, falling back to MemorySaver")
        except Exception as e:
            logger.warning(f"⚠️  Redis connection failed ({e}), falling back to MemorySaver")

    logger.info("🗂️  Using in-memory MemorySaver (conversations lost on restart)")
    return MemorySaver()


# ── Singleton compiled graph ──
compass_agent = build_compass_graph()
