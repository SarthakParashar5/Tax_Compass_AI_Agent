"""
Compass AI — Intent Router

Detects the user's intent and routes to the correct
response mode.  Mirrors the 7 Copilot Studio topics:

1. Personal Tax
2. Business Tax
3. Tax Planning
4. Trust Documents Order
5. SMSF Documents Order
6. Capital Gains Tax Research Session
7. Platform Support

The MANDATORY FIRST STEP from Copilot Studio instructions:
"Before answering any query, detect selected topic."
"""

from loguru import logger


# ──────────────────────────────────────────────────────────────
# Topic trigger keywords
# (Equivalent to Copilot Studio Topic trigger phrases)
# ──────────────────────────────────────────────────────────────

_PERSONAL_TAX_KEYWORDS = [
    "deduction", "deductions", "claim", "work from home", "wfh",
    "work-related", "self-education", "depreciating", "offset",
    "offsets", "medicare", "medicare levy", "salary packaging",
    "salary sacrifice", "superannuation", "super contribution",
    "private health", "zone offset", "hecs", "help debt",
    "residency", "resident", "tax resident", "foreign income",
    "working holiday", "personal tax", "tax return",
    "individual tax", "income tax", "occupation",
]

_BUSINESS_TAX_KEYWORDS = [
    "gst", "goods and services tax", "bas", "business activity statement",
    "gst registration", "gst threshold", "gst turnover",
    "division 7a", "div 7a", "psi", "personal services income",
    "fbt", "fringe benefit", "fringe benefits tax",
    "entity obligation", "small business concession",
    "small business", "company tax", "business tax",
    "abn", "sole trader", "partnership", "pty ltd",
    "contractor", "payg", "withholding",
]

_TAX_PLANNING_KEYWORDS = [
    "tax planning", "distribution", "entity comparison",
    "entity structure", "income vs capital", "loss utilization",
    "loss carry forward", "cgt concession", "part iva",
    "anti-avoidance", "tax minimisation", "tax minimization",
    "restructure", "restructuring", "optimal structure",
    "timing", "year-end planning", "tax strategy",
    "wealth structuring", "succession",
]

_TRUST_DOCUMENTS_KEYWORDS = [
    "trust document", "trust deed", "trust order",
    "create trust", "establish trust", "new trust",
    "family trust", "discretionary trust", "unit trust",
    "hybrid trust", "fixed trust", "trust setup",
    "trustee", "appointor", "settlor", "beneficiary",
    "beneficiaries", "vesting date", "trust name",
    "trust type", "trust documents order",
    "generate trust", "prepare trust",
]

_SMSF_DOCUMENTS_KEYWORDS = [
    "smsf document", "smsf deed", "smsf order",
    "create smsf", "establish smsf", "new smsf",
    "self managed super", "self-managed super",
    "super fund document", "superannuation fund deed",
    "smsf setup", "corporate trustee", "individual trustee",
    "generate smsf", "prepare smsf", "smsf documents order",
]

_CGT_RESEARCH_KEYWORDS = [
    "capital gain", "capital gains", "cgt", "capital loss",
    "cost base", "cost-base", "cgt discount", "50 percent discount",
    "cgt event", "disposal", "s102-5", "s104-10",
    "s110-25", "s115-25", "contract date", "settlement date",
    "cgt concession", "main residence exemption",
    "six year rule", "6 year rule",
    "capital gains tax research", "cgt research",
    "rollover", "small business cgt",
]

_PLATFORM_SUPPORT_KEYWORDS = [
    "upload", "subscription", "cancel subscription",
    "payment", "billing", "export", "profile",
    "2fa", "two factor", "security", "password",
    "account", "settings", "platform", "how do i",
    "navigate", "file library", "agent consultation",
    "missed deadline", "lodgment deadline",
    "ai research", "platform support",
    "help me use", "where is", "how to",
]


def intent_detection_node(state: dict) -> dict:
    """
    Detect user intent from the latest message.

    Maps to one of the 7 Copilot Studio topics:
    - personal_tax
    - business_tax
    - tax_planning
    - trust_documents_order
    - smsf_documents_order
    - cgt_research
    - platform_support

    If no clear topic is detected, defaults to ``personal_tax``
    (most common topic) and lets the LLM handle clarification.
    """
    messages = state.get("messages", [])

    # Extract latest user message
    user_msg = ""
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "human":
            user_msg = msg.content.lower()
            break
        elif isinstance(msg, tuple) and msg[0] == "user":
            user_msg = msg[1].lower()
            break

    if not user_msg:
        logger.warning("⚠️  Router: no user message found — defaulting to personal_tax")
        return {"intent": "personal_tax"}

    # ── Priority-ordered intent matching ──
    # Trust Documents Order (highest priority — structured workflow)
    if any(kw in user_msg for kw in _TRUST_DOCUMENTS_KEYWORDS):
        logger.info("🎯 Topic detected: Trust Documents Order")
        return {"intent": "trust_documents_order"}

    # SMSF Documents Order
    if any(kw in user_msg for kw in _SMSF_DOCUMENTS_KEYWORDS):
        logger.info("🎯 Topic detected: SMSF Documents Order")
        return {"intent": "smsf_documents_order"}

    # CGT Research Session
    if any(kw in user_msg for kw in _CGT_RESEARCH_KEYWORDS):
        logger.info("🎯 Topic detected: Capital Gains Tax Research Session")
        return {"intent": "cgt_research"}

    # Platform Support
    if any(kw in user_msg for kw in _PLATFORM_SUPPORT_KEYWORDS):
        logger.info("🎯 Topic detected: Platform Support")
        return {"intent": "platform_support"}

    # Tax Planning
    if any(kw in user_msg for kw in _TAX_PLANNING_KEYWORDS):
        logger.info("🎯 Topic detected: Tax Planning")
        return {"intent": "tax_planning"}

    # Business Tax
    if any(kw in user_msg for kw in _BUSINESS_TAX_KEYWORDS):
        logger.info("🎯 Topic detected: Business Tax")
        return {"intent": "business_tax"}

    # Personal Tax (broadest — fallback before general)
    if any(kw in user_msg for kw in _PERSONAL_TAX_KEYWORDS):
        logger.info("🎯 Topic detected: Personal Tax")
        return {"intent": "personal_tax"}

    # General fallback — let the LLM classify
    logger.info("🎯 No specific topic matched — defaulting to general_chat")
    return {"intent": "general_chat"}


def route_by_intent(state: dict) -> str:
    """
    Conditional edge function — returns the node name
    to route to based on detected intent.

    Maps each of the 7 Copilot Studio topics to a
    dedicated graph node.
    """
    intent = state.get("intent", "general_chat")

    routing_map = {
        "personal_tax": "personal_tax_node",
        "business_tax": "business_tax_node",
        "tax_planning": "tax_planning_node",
        "trust_documents_order": "trust_documents_node",
        "smsf_documents_order": "smsf_documents_node",
        "cgt_research": "cgt_research_node",
        "platform_support": "platform_support_node",
        "general_chat": "general_retrieval_node",
    }

    target = routing_map.get(intent, "general_retrieval_node")
    logger.info(f"🔀 Routing → {target}")
    return target
