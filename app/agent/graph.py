"""
Compass AI — LangGraph Agent Orchestrator

The main graph — equivalent to the Copilot Studio agent engine.
Replaces the entire Copilot Studio "Overview" page.

Wires together:
- Intent Router       → 7 Copilot Studio Topics
- Topic-specific Nodes → Knowledge retrieval per mode
- Reasoning Node      → Claude Sonnet + Instructions + Tools
- Tool Executor       → PDF generation, payment verification
- Memory              → Conversation session persistence

Architecture
────────────
    START
      │
      ▼
  intent_router  ──(conditional)──►  personal_tax_node
      │                               business_tax_node
      │                               tax_planning_node
      │                               trust_documents_node
      │                               smsf_documents_node
      │                               cgt_research_node
      │                               platform_support_node
      │                               general_retrieval_node
      │
      ▼
  reasoning_node  ◄── (all topic nodes feed here)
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
from app.nodes.gst_node import cgt_research_node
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


def build_compass_graph():
    """
    Build and compile the full Compass AI agent graph.

    Maps the 7 Copilot Studio topics + general fallback:
    1. Personal Tax        → personal_tax_node
    2. Business Tax        → business_tax_node
    3. Tax Planning        → tax_planning_node
    4. Trust Documents Order → trust_documents_node
    5. SMSF Documents Order → smsf_documents_node
    6. CGT Research Session → cgt_research_node
    7. Platform Support    → platform_support_node
    8. General (fallback)  → general_retrieval_node

    Returns
    -------
    CompiledGraph
        The compiled LangGraph with memory checkpointer.
    """
    logger.info("🏗️  Building Compass AI agent graph…")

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
    builder.add_node("cgt_research_node", cgt_research_node)
    builder.add_node("platform_support_node", platform_support_node)
    builder.add_node("general_retrieval_node", general_retrieval_node)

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
            "cgt_research_node": "cgt_research_node",
            "platform_support_node": "platform_support_node",
            "general_retrieval_node": "general_retrieval_node",
        },
    )

    # ── All topic nodes feed into reasoning ──
    builder.add_edge("personal_tax_node", "reasoning_node")
    builder.add_edge("business_tax_node", "reasoning_node")
    builder.add_edge("tax_planning_node", "reasoning_node")
    builder.add_edge("trust_documents_node", "reasoning_node")
    builder.add_edge("smsf_documents_node", "reasoning_node")
    builder.add_edge("cgt_research_node", "reasoning_node")
    builder.add_edge("platform_support_node", "reasoning_node")
    builder.add_edge("general_retrieval_node", "reasoning_node")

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

    # ── Compile with memory (conversation persistence) ──
    memory = MemorySaver()
    graph = builder.compile(checkpointer=memory)

    logger.success("✅ Compass AI agent graph compiled successfully")

    return graph


# ── Singleton compiled graph ──
compass_agent = build_compass_graph()
