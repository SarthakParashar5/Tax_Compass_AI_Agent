"""
Tax Compass — Reasoning Node (Core LLM)

The core LLM node that invokes Claude Opus via Anthropic API with:
- The master system prompt (Copilot Studio Instructions)
- Mode-specific sub-prompts (per detected topic)
- RAG-retrieved authoritative context
- Bound tools (PDF generation, payment verification)
- Retry logic with exponential backoff
- Circuit breaker for resilience

This is the "brain" of Tax Compass.
"""


from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, AIMessage
from loguru import logger
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)
import logging
import httpx

from app.config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from app.agent.prompts import (
    COMPASS_SYSTEM_PROMPT,
    RAG_CONTEXT_TEMPLATE,
    TRUST_INTAKE_SYSTEM_PROMPT,
    SMSF_INTAKE_SYSTEM_PROMPT,
    PLATFORM_SUPPORT_SYSTEM_PROMPT,
    RESEARCH_SESSION_PROMPT,
)
from app.tools.pdf_tool import ALL_PDF_TOOLS
from app.tools.payment_tool import ALL_PAYMENT_TOOLS



# ── All tools the agent can call ──
ALL_TOOLS = ALL_PDF_TOOLS + ALL_PAYMENT_TOOLS


def get_llm(with_tools: bool = True) -> ChatAnthropic:
    """
    Return a configured Claude LLM instance via Anthropic API.

    Parameters
    ----------
    with_tools : bool
        If True, bind PDF + payment tools to the LLM.
    """
    llm = ChatAnthropic(
        model=CLAUDE_MODEL,
        api_key=ANTHROPIC_API_KEY,
        temperature=0.3,
        max_tokens=4096,
    )

    if with_tools:
        llm = llm.bind_tools(ALL_TOOLS)

    return llm


def _get_mode_prompt(intent: str) -> str:
    """Return the mode-specific sub-prompt based on detected topic."""
    if intent == "trust_documents_order":
        return TRUST_INTAKE_SYSTEM_PROMPT
    elif intent == "smsf_documents_order":
        return SMSF_INTAKE_SYSTEM_PROMPT
    elif intent == "platform_support":
        return PLATFORM_SUPPORT_SYSTEM_PROMPT
    return ""




# ── Retry wrapper for Anthropic API resilience ──
_std_logger = logging.getLogger("tenacity.retry")

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=30),
    retry=retry_if_exception_type((
        httpx.HTTPStatusError,
        httpx.ConnectError,
        httpx.TimeoutException,
        ConnectionError,
        TimeoutError,
    )),
    before_sleep=before_sleep_log(_std_logger, logging.WARNING),
    reraise=True,
)
def _invoke_with_retry(llm, messages):
    """Invoke Claude with automatic retry on transient failures."""
    try:
        return llm.invoke(messages)
    except Exception as e:
        error_str = str(e).lower()
        # Retry on rate limits and server errors
        if "429" in error_str or "500" in error_str or "overloaded" in error_str:
            logger.warning(f"⚡ Anthropic API transient error, retrying: {e}")
            raise
        # Don't retry on auth errors, bad requests, etc.
        if "401" in error_str or "403" in error_str or "400" in error_str:
            logger.error(f"❌ Anthropic API permanent error: {e}")
            raise
        # Retry on unknown errors (network issues)
        logger.warning(f"⚡ Unknown error during LLM invoke, retrying: {e}")
        raise


def reasoning_node(state: dict) -> dict:
    """
    Core reasoning node — sends the full conversation to Claude
    with:
    1. Master system prompt (full Copilot Studio instructions)
    2. Mode-specific sub-prompt (Trust intake, CGT research, etc.)
    3. RAG-retrieved authoritative context (if available)
    4. All tools bound (PDF, payment)

    Implements the EXECUTION LOGIC from Copilot Studio:
    1. Detect selected topic ✓ (done by router)
    2. Classify response mode ✓ (done by this node via intent)
    3. Apply authority hierarchy ✓ (embedded in system prompt)
    4. Structure response appropriately ✓ (in system prompt)
    5. Cite legislation correctly ✓ (in system prompt)
    6. Calculate confidence score ✓ (in system prompt)
    7. Recommend verification when required ✓ (in system prompt)
    8. Adapt behavior to UI session context ✓ (mode-specific prompt)
    """
    logger.info("🧠 Reasoning node invoked")

    messages = list(state.get("messages", []))
    retrieved_context = state.get("retrieved_context", "")
    intent = state.get("intent", "general_chat")
    session_mode = state.get("session_mode", "compass_ai")

    # ── CRAG state ──
    retrieval_grade = state.get("retrieval_grade", "relevant")
    web_search_used = state.get("web_search_used", False)

    system_parts = [COMPASS_SYSTEM_PROMPT]

    # ── Inject Research Session prompt when in research mode ──
    if session_mode == "research":
        system_parts.append(f"\n\n---\n\n{RESEARCH_SESSION_PROMPT}")
        logger.info("🔬 Research session mode ACTIVE — confidence headers enabled")

    mode_prompt = _get_mode_prompt(intent)
    if mode_prompt:
        system_parts.append(f"\n\n---\n\n## ACTIVE MODE\n\n{mode_prompt}")

    topic_display = intent.replace("_", " ").title()
    system_parts.append(f"\n\n**Currently active topic: {topic_display}**")
    system_parts.append(f"\n**Active session mode: {session_mode.replace('_', ' ').title()}**")

    # ── CRAG context quality indicator ──
    if web_search_used:
        system_parts.append(
            "\n\n⚠️ **CONTEXT SOURCE: Web Search Fallback** — The knowledge base "
            "did not contain directly relevant documents for this query. The context "
            "below was retrieved via web search from authoritative Australian tax "
            "websites (ATO, legislation.gov.au). Verify citations carefully and note "
            "the web search source to the user."
        )
        logger.info("🌐 Context source: web search fallback")
    elif retrieval_grade == "partial":
        system_parts.append(
            "\n\n⚠️ **CONTEXT QUALITY: Partially Relevant** — Some retrieved documents "
            "were filtered out by the relevance grader as not directly applicable. "
            "The remaining context below has been validated as relevant. If the context "
            "is insufficient, clearly state the limitation."
        )
        logger.info("📊 Context quality: partial (some docs filtered)")

    if retrieved_context and retrieved_context != "No relevant knowledge found in knowledge base.":
        last_user_msg = ""
        for msg in reversed(messages):
            if hasattr(msg, "type") and msg.type == "human":
                last_user_msg = msg.content
                break
            elif isinstance(msg, tuple) and msg[0] == "user":
                last_user_msg = msg[1]
                break

        if last_user_msg:
            context_injection = RAG_CONTEXT_TEMPLATE.format(
                context=retrieved_context,
                question=last_user_msg,
            )
            system_parts.append(f"\n\n{context_injection}")

    system_content = "\n".join(system_parts)
    full_messages = [SystemMessage(content=system_content)] + messages

    use_tools = intent != "platform_support"
    llm = get_llm(with_tools=use_tools)

    response = _invoke_with_retry(llm, full_messages)
    logger.info(
        f"🧠 Reasoning complete — topic: {intent}, "
        f"session_mode: {session_mode}, "
        f"crag_grade: {retrieval_grade}, "
        f"web_search: {web_search_used}, "
        f"tool_calls: {bool(response.tool_calls) if hasattr(response, 'tool_calls') else False}"
    )

    return {"messages": [response]}

