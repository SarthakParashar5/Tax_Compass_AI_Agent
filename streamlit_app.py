"""
Tax Compass — Streamlit Testing UI

A premium chat interface for testing the LangGraph agent
while the Next.js frontend + NestJS backend are being built.

Run with:
    streamlit run streamlit_app.py
"""

import re
import uuid
import asyncio
import streamlit as st
from loguru import logger

# ── Must set page config FIRST (before any other st calls) ──
st.set_page_config(
    page_title="Tax Compass — Assistant",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Import agent components (after page config) ──
from app.config import validate_config, CLAUDE_MODEL
from app.vectorstore.retriever import initialise_vectorstore
from app.agent.graph import compass_agent


# ──────────────────────────────────────────────
# Initialise agent on first load
# ──────────────────────────────────────────────
@st.cache_resource
def init_agent():
    """One-time agent initialisation."""
    validate_config()
    initialise_vectorstore()
    logger.success("✅ Agent initialised for Streamlit")
    return True


init_agent()


# ──────────────────────────────────────────────
# Async helper
# ──────────────────────────────────────────────
def run_async(coro):
    """Run an async coroutine in a new event loop."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# ──────────────────────────────────────────────
# Research response parser & renderer
# ──────────────────────────────────────────────
def parse_research_response(text: str) -> dict:
    """
    Parse the LLM response to extract confidence header data.
    Returns a dict with:
      - confidence_score (float or None)
      - research_type (str or None)
      - is_lower_confidence (bool)
      - lower_confidence_text (str) — full warning block text
      - clean_content (str) — response body with headers/warnings stripped
    """
    result = {
        "confidence_score": None,
        "research_type": None,
        "is_lower_confidence": False,
        "lower_confidence_reasons": [],
        "clean_content": text,
    }

    lines = text.strip().split("\n")
    clean_lines = list(lines)  # copy
    lines_to_remove = set()

    for i, line in enumerate(lines):
        stripped = line.strip()

        # Match confidence line: **Confidence:** 0.xx | **Deep Search Completed**
        conf_match = re.search(r'\*\*Confidence:?\*\*\s*:?\s*(0\.\d+)', stripped)
        if conf_match:
            result["confidence_score"] = float(conf_match.group(1))
            lines_to_remove.add(i)
            continue

        # Match research type line: **Research Type:** ...
        rt_match = re.search(r'\*\*Research Type:?\*\*\s*:?\s*(.+)', stripped)
        if rt_match:
            result["research_type"] = rt_match.group(1).strip()
            lines_to_remove.add(i)
            continue

        # Match lower confidence warning block
        if 'Lower Confidence' in stripped and ('Expert Review' in stripped or 'Verification' in stripped):
            result["is_lower_confidence"] = True
            lines_to_remove.add(i)
            # Collect subsequent "Possible reasons" lines
            for j in range(i + 1, min(i + 5, len(lines))):
                sub = lines[j].strip()
                if sub.startswith('Possible reasons') or sub.startswith('- ') or sub.startswith('• '):
                    # Extract the reasons
                    reasons_text = sub.replace('Possible reasons:', '').replace('Possible reasons include:', '').strip()
                    if reasons_text:
                        result["lower_confidence_reasons"] = [
                            r.strip() for r in reasons_text.split(',') if r.strip()
                        ]
                    lines_to_remove.add(j)
                elif not sub:
                    lines_to_remove.add(j)
                else:
                    break
            continue

    # Also check if confidence < 0.75 even if no explicit warning block
    if result["confidence_score"] and result["confidence_score"] < 0.75:
        result["is_lower_confidence"] = True

    # Build clean content — remove parsed lines and leading blank lines
    clean_lines = [l for idx, l in enumerate(lines) if idx not in lines_to_remove]
    # Strip leading empty lines
    while clean_lines and not clean_lines[0].strip():
        clean_lines.pop(0)
    result["clean_content"] = "\n".join(clean_lines)

    return result


def render_research_header(parsed: dict) -> str:
    """
    Render the confidence badge and optional warning callout
    as styled HTML matching the Figma design.
    Returns HTML string.
    """
    if parsed["confidence_score"] is None:
        return ""

    score = parsed["confidence_score"]
    is_high = score >= 0.75

    # Badge colors
    if is_high:
        dot_color = "#10b981"  # green
        badge_bg = "rgba(16, 185, 129, 0.1)"
        badge_border = "rgba(16, 185, 129, 0.3)"
        badge_text = "#10b981"
        status_text = "Deep research completed"
    else:
        dot_color = "#f59e0b"  # amber
        badge_bg = "rgba(245, 158, 11, 0.1)"
        badge_border = "rgba(245, 158, 11, 0.3)"
        badge_text = "#f59e0b"
        status_text = "Verification Recommended"

    # Confidence badge
    html = (
        '<div class="confidence-badge-row">'
        '  <span class="confidence-badge" style="'
        f'    background: {badge_bg};'
        f'    border: 1px solid {badge_border};'
        f'    color: {badge_text};'
        '  ">'
        f'    <span class="confidence-dot" style="background: {dot_color};"></span>'
        f'    Confidence: {score:.2f}'
        '  </span>'
        f'  <span class="confidence-status" style="color: {badge_text};">{status_text}</span>'
        '</div>'
    )

    # Lower confidence warning callout
    if parsed["is_lower_confidence"] and not is_high:
        reasons_html = ""
        if parsed["lower_confidence_reasons"]:
            reasons_items = "".join(
                f'<li>{r}</li>' for r in parsed["lower_confidence_reasons"]
            )
            reasons_html = (
                '<p style="color: #94a3b8; font-size: 0.85rem; margin: 0.5rem 0 0.4rem 0;">'
                'This is a complex legal question with multiple variables. '
                'While the information below is based on general principles, '
                'we strongly recommend getting this verified by a qualified professional due to:'
                '</p>'
                f'<ul class="confidence-reasons">{reasons_items}</ul>'
            )
        else:
            reasons_html = (
                '<p style="color: #94a3b8; font-size: 0.85rem; margin: 0.5rem 0 0;">'
                'This response involves interpretative complexity. '
                'Professional review is recommended before relying on this guidance.'
                '</p>'
            )

        html += (
            '<div class="lower-confidence-callout">'
            '  <div class="callout-header">'
            '    <span class="callout-icon">⚠️</span>'
            '    <strong>Lower Confidence – Expert Review Recommended</strong>'
            '  </div>'
            f'  {reasons_html}'
            '</div>'
        )

    return html


def render_research_message(content: str, container):
    """
    Parse a research response and render it with styled
    confidence badge + callout + clean content.
    """
    parsed = parse_research_response(content)

    if parsed["confidence_score"] is not None:
        header_html = render_research_header(parsed)
        container.markdown(header_html, unsafe_allow_html=True)
        container.markdown(parsed["clean_content"])
    else:
        container.markdown(content)


# ──────────────────────────────────────────────
# Session state defaults
# ──────────────────────────────────────────────
if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:12]}"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "intents" not in st.session_state:
    st.session_state.intents = []
if "conversation_count" not in st.session_state:
    st.session_state.conversation_count = 0
if "session_mode" not in st.session_state:
    st.session_state.session_mode = "compass_ai"


# ──────────────────────────────────────────────
# Custom CSS — Premium Dark Theme
# ──────────────────────────────────────────────
st.markdown("""
<style>
    /* ── Import premium fonts ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ── Root variables ── */
    :root {
        --bg-primary: #0a0e1a;
        --bg-secondary: #111827;
        --bg-card: #1a1f35;
        --bg-hover: #232942;
        --accent-primary: #6366f1;
        --accent-secondary: #818cf8;
        --accent-glow: rgba(99, 102, 241, 0.15);
        --text-primary: #f1f5f9;
        --text-secondary: #94a3b8;
        --text-muted: #64748b;
        --border-color: #1e293b;
        --success: #10b981;
        --warning: #f59e0b;
        --error: #ef4444;
        --gradient-primary: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a78bfa 100%);
        --gradient-card: linear-gradient(145deg, #1a1f35 0%, #151a2e 100%);
    }

    /* ── Global styles ── */
    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* ── Hide Streamlit branding ── */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {
        background: rgba(10, 14, 26, 0.95) !important;
        backdrop-filter: blur(20px);
        border-bottom: 1px solid var(--border-color);
    }

    /* ── Main container ── */
    .main .block-container {
        max-width: 1200px;
        padding: 2rem 3rem;
    }

    /* ── Hero header ── */
    .hero-header {
        background: var(--gradient-card);
        border: 1px solid var(--border-color);
        border-radius: 20px;
        padding: 2rem 2.5rem;
        margin-bottom: 1.5rem;
        position: relative;
        overflow: hidden;
    }

    .hero-header::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 3px;
        background: var(--gradient-primary);
        border-radius: 20px 20px 0 0;
    }

    .hero-title {
        font-size: 1.75rem;
        font-weight: 700;
        background: var(--gradient-primary);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin: 0 0 0.25rem 0;
        letter-spacing: -0.02em;
    }

    .hero-subtitle {
        color: var(--text-secondary);
        font-size: 0.9rem;
        font-weight: 400;
        margin: 0;
    }

    /* ── Status badge ── */
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.1);
        border: 1px solid rgba(16, 185, 129, 0.25);
        color: #10b981;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 500;
        margin-top: 0.5rem;
    }

    .status-dot {
        width: 6px;
        height: 6px;
        background: #10b981;
        border-radius: 50%;
        animation: pulse-dot 2s infinite;
    }

    @keyframes pulse-dot {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.4; }
    }

    /* ── Chat container ── */
    .chat-container {
        background: var(--gradient-card);
        border: 1px solid var(--border-color);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        min-height: 450px;
        max-height: 600px;
        overflow-y: auto;
    }

    /* ── Message bubbles ── */
    .msg-user {
        display: flex;
        justify-content: flex-end;
        margin-bottom: 1rem;
    }

    .msg-ai {
        display: flex;
        justify-content: flex-start;
        margin-bottom: 1rem;
    }

    .bubble-user {
        background: var(--gradient-primary);
        color: white;
        padding: 0.85rem 1.25rem;
        border-radius: 18px 18px 4px 18px;
        max-width: 75%;
        font-size: 0.9rem;
        line-height: 1.6;
        box-shadow: 0 4px 15px rgba(99, 102, 241, 0.2);
    }

    .bubble-ai {
        background: var(--bg-card);
        border: 1px solid var(--border-color);
        color: var(--text-primary);
        padding: 1rem 1.25rem;
        border-radius: 18px 18px 18px 4px;
        max-width: 80%;
        font-size: 0.9rem;
        line-height: 1.7;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.15);
    }

    .bubble-ai strong {
        color: var(--accent-secondary);
    }

    /* ── Avatar icons ── */
    .avatar {
        width: 36px;
        height: 36px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
        flex-shrink: 0;
        margin: 0 8px;
    }

    .avatar-user {
        background: linear-gradient(135deg, #6366f1, #8b5cf6);
    }

    .avatar-ai {
        background: linear-gradient(135deg, #1e293b, #334155);
        border: 1px solid var(--border-color);
    }

    /* ── Sidebar styles ── */
    section[data-testid="stSidebar"] {
        background: var(--bg-secondary) !important;
        border-right: 1px solid var(--border-color);
    }

    .sidebar-card {
        background: var(--gradient-card);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 1rem;
    }

    .sidebar-card-title {
        color: var(--text-secondary);
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.5rem;
    }

    .sidebar-card-value {
        color: var(--text-primary);
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.82rem;
        word-break: break-all;
    }

    /* ── Intent chip ── */
    .intent-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(99, 102, 241, 0.1);
        border: 1px solid rgba(99, 102, 241, 0.25);
        color: var(--accent-secondary);
        padding: 4px 12px;
        border-radius: 8px;
        font-size: 0.75rem;
        font-weight: 500;
        font-family: 'JetBrains Mono', monospace;
    }

    /* ── Quick action buttons ── */
    .quick-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 0.5rem;
    }

    /* ── Spinner override ── */
    .stSpinner > div {
        border-color: var(--accent-primary) !important;
    }

    /* ── Typing indicator ── */
    .typing-indicator {
        display: flex;
        align-items: center;
        gap: 4px;
        padding: 0.5rem 0;
    }

    .typing-dot {
        width: 8px;
        height: 8px;
        background: var(--accent-secondary);
        border-radius: 50%;
        animation: typing-bounce 1.4s infinite ease-in-out;
    }

    .typing-dot:nth-child(2) { animation-delay: 0.2s; }
    .typing-dot:nth-child(3) { animation-delay: 0.4s; }

    @keyframes typing-bounce {
        0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
        40% { transform: translateY(-6px); opacity: 1; }
    }

    /* ── Model badge ── */
    .model-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.1), rgba(139, 92, 246, 0.1));
        border: 1px solid rgba(99, 102, 241, 0.2);
        color: var(--accent-secondary);
        padding: 6px 14px;
        border-radius: 10px;
        font-size: 0.8rem;
        font-weight: 500;
        font-family: 'JetBrains Mono', monospace;
    }

    /* ── Topic selector buttons ── */
    div[data-testid="stButton"] > button {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        color: var(--text-primary) !important;
        border-radius: 10px !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 0.82rem !important;
        padding: 0.5rem 1rem !important;
        transition: all 0.2s ease !important;
    }

    div[data-testid="stButton"] > button:hover {
        background: var(--bg-hover) !important;
        border-color: var(--accent-primary) !important;
        box-shadow: 0 0 20px var(--accent-glow) !important;
    }

    /* ── Chat input styling ── */
    .stChatInput {
        border-color: var(--border-color) !important;
    }

    div[data-testid="stChatInput"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 14px !important;
    }

    /* ── Session mode selector ── */
    .session-mode-card {
        background: var(--gradient-card);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 1rem;
    }

    .session-mode-title {
        color: var(--text-secondary);
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.75rem;
    }

    /* ── Radio button styling for session mode ── */
    div[data-testid="stRadio"] > div {
        gap: 4px !important;
    }

    div[data-testid="stRadio"] label {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 8px !important;
        padding: 0.5rem 0.75rem !important;
        margin-bottom: 4px !important;
        transition: all 0.2s ease !important;
        font-size: 0.82rem !important;
    }

    div[data-testid="stRadio"] label:hover {
        border-color: var(--accent-primary) !important;
        box-shadow: 0 0 15px var(--accent-glow) !important;
    }

    /* ── Research mode active badge ── */
    .research-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.15), rgba(251, 191, 36, 0.1));
        border: 1px solid rgba(245, 158, 11, 0.35);
        color: #fbbf24;
        padding: 6px 14px;
        border-radius: 10px;
        font-size: 0.8rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        animation: research-glow 2s infinite;
    }

    @keyframes research-glow {
        0%, 100% { box-shadow: 0 0 8px rgba(245, 158, 11, 0.15); }
        50% { box-shadow: 0 0 20px rgba(245, 158, 11, 0.3); }
    }

    /* ── Research mode hero accent ── */
    .hero-header-research::before {
        background: linear-gradient(135deg, #f59e0b 0%, #fbbf24 50%, #f97316 100%) !important;
    }

    /* ── Research section title ── */
    .research-topics-title {
        color: #fbbf24;
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.75rem;
        display: flex;
        align-items: center;
        gap: 6px;
    }

    /* ── Research topic buttons ── */
    .research-btn > button {
        background: linear-gradient(145deg, rgba(245, 158, 11, 0.08), rgba(251, 191, 36, 0.05)) !important;
        border: 1px solid rgba(245, 158, 11, 0.25) !important;
        color: #fbbf24 !important;
    }

    .research-btn > button:hover {
        border-color: #f59e0b !important;
        box-shadow: 0 0 20px rgba(245, 158, 11, 0.2) !important;
    }

    /* ── Confidence badge row ── */
    .confidence-badge-row {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 1rem;
        flex-wrap: wrap;
    }

    .confidence-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 14px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
    }

    .confidence-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        flex-shrink: 0;
    }

    .confidence-status {
        font-size: 0.85rem;
        font-weight: 500;
    }

    /* ── Lower confidence callout box ── */
    .lower-confidence-callout {
        background: rgba(245, 158, 11, 0.06);
        border: 1px solid rgba(245, 158, 11, 0.3);
        border-left: 4px solid #f59e0b;
        border-radius: 10px;
        padding: 1rem 1.25rem;
        margin-bottom: 1.25rem;
    }

    .callout-header {
        display: flex;
        align-items: center;
        gap: 8px;
        color: #f1f5f9;
        font-size: 0.9rem;
    }

    .callout-icon {
        font-size: 1.1rem;
    }

    .confidence-reasons {
        margin: 0.4rem 0 0 1.25rem;
        padding: 0;
        color: #94a3b8;
        font-size: 0.82rem;
        line-height: 1.7;
    }

    .confidence-reasons li {
        margin-bottom: 2px;
    }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────
with st.sidebar:
    # Logo & title
    st.markdown("""
    <div style="text-align: center; padding: 1rem 0 1.5rem 0;">
        <div style="font-size: 2.5rem; margin-bottom: 0.25rem;">🧭</div>
        <div style="font-size: 1.1rem; font-weight: 700; background: linear-gradient(135deg, #6366f1, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">Tax Compass</div>
        <div style="color: #64748b; font-size: 0.7rem; margin-top: 2px;">Testing Console v1.0</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Session info
    st.markdown(f"""
    <div class="sidebar-card">
        <div class="sidebar-card-title">🔗 Thread ID</div>
        <div class="sidebar-card-value">{st.session_state.thread_id}</div>
    </div>
    """, unsafe_allow_html=True)

    # Model info
    st.markdown(f"""
    <div class="sidebar-card">
        <div class="sidebar-card-title">🤖 LLM Model</div>
        <div class="model-badge">🧪 {CLAUDE_MODEL}</div>
    </div>
    """, unsafe_allow_html=True)

    # Message count
    msg_count = len([m for m in st.session_state.messages if m["role"] == "user"])
    st.markdown(f"""
    <div class="sidebar-card">
        <div class="sidebar-card-title">💬 Messages</div>
        <div class="sidebar-card-value" style="font-size: 1.5rem; font-weight: 700; color: #6366f1;">{msg_count}</div>
    </div>
    """, unsafe_allow_html=True)

    # Latest intent
    latest_intent = st.session_state.intents[-1] if st.session_state.intents else "—"
    st.markdown(f"""
    <div class="sidebar-card">
        <div class="sidebar-card-title">🎯 Detected Intent</div>
        <div class="intent-chip">⚡ {latest_intent}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # New conversation button
    if st.button("🔄 New Conversation", use_container_width=True):
        st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:12]}"
        st.session_state.messages = []
        st.session_state.intents = []
        st.session_state.conversation_count += 1
        st.rerun()

    st.markdown("")

    # ── Session mode selector ──
    st.markdown("""
    <div class="session-mode-title">🔀 Session Mode</div>
    """, unsafe_allow_html=True)

    mode_labels = {
        "compass_ai": "🧭 Compass AI",
        "research": "🔬 Research",
        "order_document": "📄 Order Document",
    }
    mode_keys = list(mode_labels.keys())
    mode_display = list(mode_labels.values())

    current_index = mode_keys.index(st.session_state.session_mode) if st.session_state.session_mode in mode_keys else 0

    selected_label = st.radio(
        "Session Mode",
        options=mode_display,
        index=current_index,
        label_visibility="collapsed",
        key="session_mode_radio",
    )

    # Map display label back to key
    selected_mode = mode_keys[mode_display.index(selected_label)]
    if selected_mode != st.session_state.session_mode:
        st.session_state.session_mode = selected_mode
        # Clear conversation when switching modes
        st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:12]}"
        st.session_state.messages = []
        st.session_state.intents = []
        st.rerun()

    # Show mode description
    mode_descriptions = {
        "compass_ai": "General tax assistant — no confidence scoring",
        "research": "Deep research with confidence headers & structured analysis",
        "order_document": "Guided document preparation workflow",
    }
    st.markdown(f"""
    <div style="color: #64748b; font-size: 0.7rem; margin: -0.5rem 0 1rem 0; padding: 0 0.25rem;">
        {mode_descriptions[st.session_state.session_mode]}
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # ── Quick Topics (mode-dependent) ──
    if st.session_state.session_mode == "research":
        # Research-specific topics
        st.markdown("""
        <div class="research-topics-title">🔬 Research Topics</div>
        """, unsafe_allow_html=True)

        research_topics = {
            "🏠 CGT on Property": "Can you do research on this: I'm planning to sell an investment property that I've owned for 5 years. Can you explain how Capital Gains Tax (CGT) applies to investment properties in Australia, and what deductions or discounts I might be eligible for?",
            "💼 Division 7A": "Can you do research on this: How does Division 7A apply when a private company makes a loan to a shareholder or associate, and what are the compliance requirements?",
            "📋 WFH Deductions": "Can you do research on this: What are the current ATO rules for claiming work from home deductions under the revised fixed rate method?",
            "🏦 SMSF Rules": "Can you do research on this: What are the sole purpose test requirements for SMSFs and how does the ATO enforce compliance?",
            "⚖️ Part IVA": "Can you do research on this: How does Part IVA anti-avoidance apply to trust distribution arrangements and what are the key risk indicators?",
            "🌏 Tax Residency": "Can you do research on this: How are the tax residency tests applied for individuals who work remotely from overseas for an Australian employer?",
        }

        for label, prompt in research_topics.items():
            if st.button(label, use_container_width=True, key=f"rt_{label}"):
                st.session_state.pending_message = prompt
                st.rerun()
    else:
        # Standard quick topics
        st.markdown("""
        <div class="sidebar-card-title" style="margin-bottom: 0.75rem;">⚡ Quick Topics</div>
        """, unsafe_allow_html=True)

        quick_topics = {
            "📋 Personal Tax": "What deductions can I claim for working from home?",
            "🏢 Business Tax": "What are the GST registration requirements for my small business?",
            "📊 Tax Planning": "Compare sole trader vs company structure for tax planning",
            "📄 Trust Documents": "I want to create a new family trust document",
            "🏦 SMSF Documents": "I need to set up a new self-managed super fund",
            "❓ Platform Help": "How do I upload documents to the platform?",
        }

        for label, prompt in quick_topics.items():
            if st.button(label, use_container_width=True, key=f"qt_{label}"):
                st.session_state.pending_message = prompt
                st.rerun()


# ──────────────────────────────────────────────
# Main content
# ──────────────────────────────────────────────

# Hero header — adapts to session mode
hero_class = "hero-header hero-header-research" if st.session_state.session_mode == "research" else "hero-header"
hero_subtitle_map = {
    "compass_ai": "LangGraph-powered Australian Tax AI Agent • Testing Console",
    "research": "Deep Research Mode • Confidence Scoring Active • Structured Analysis",
    "order_document": "Document Preparation Workflow • Guided Intake",
}
_hero_subtitle = hero_subtitle_map[st.session_state.session_mode]
_research_badge = '<span class="research-badge">🔬 Research Session Active</span>' if st.session_state.session_mode == "research" else ""

hero_html = (
    '<div class="' + hero_class + '">'
    '    <p class="hero-title"> Tax Compass — Assistant</p>'
    '    <p class="hero-subtitle">' + _hero_subtitle + '</p>'
    '    <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap;">'
    '        <div class="status-badge">'
    '            <div class="status-dot"></div>'
    '            Agent Online'
    '        </div>'
    '        ' + _research_badge +
    '    </div>'
    '</div>'
)
st.markdown(hero_html, unsafe_allow_html=True)


# ──────────────────────────────────────────────
# Chat display
# ──────────────────────────────────────────────
if not st.session_state.messages:
    if st.session_state.session_mode == "research":
        # Research mode welcome
        st.markdown("""
        <div style="text-align: center; padding: 3rem 2rem;">
            <div style="font-size: 3rem; margin-bottom: 1rem;">🔬</div>
            <h3 style="color: #fbbf24; font-weight: 600; margin-bottom: 0.5rem;">Research Session Active</h3>
            <p style="color: #94a3b8; max-width: 550px; margin: 0 auto; line-height: 1.6;">
                Deep research mode with <strong style="color: #fbbf24;">confidence scoring</strong> and 
                <strong style="color: #fbbf24;">structured analysis</strong>. Every response includes a 
                confidence header and follows the legislative research structure.
            </p>
            <div style="margin-top: 1.5rem; display: flex; justify-content: center; gap: 8px; flex-wrap: wrap;">
                <span class="intent-chip" style="border-color: rgba(245, 158, 11, 0.25); color: #fbbf24;">📊 Confidence Scoring</span>
                <span class="intent-chip" style="border-color: rgba(245, 158, 11, 0.25); color: #fbbf24;">📚 Deep Search</span>
                <span class="intent-chip" style="border-color: rgba(245, 158, 11, 0.25); color: #fbbf24;">⚖️ Legislative Analysis</span>
                <span class="intent-chip" style="border-color: rgba(245, 158, 11, 0.25); color: #fbbf24;">📝 Structured Reports</span>
            </div>
            <p style="color: #64748b; font-size: 0.8rem; margin-top: 1.5rem;">
                💡 Use the <strong>Research Topics</strong> in the sidebar or type your research query below.
            </p>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Standard welcome message
        st.markdown("""
        <div style="text-align: center; padding: 3rem 2rem;">
            <div style="font-size: 3rem; margin-bottom: 1rem;">🧭</div>
            <h3 style="color: #f1f5f9; font-weight: 600; margin-bottom: 0.5rem;">Welcome to Tax Compass</h3>
            <p style="color: #94a3b8; max-width: 500px; margin: 0 auto; line-height: 1.6;">
                Your Australian tax assistant powered by LangGraph & Claude.
                Ask me about tax law, deductions, GST, trust documents, SMSF, or anything tax-related.
            </p>
            <div style="margin-top: 1.5rem; display: flex; justify-content: center; gap: 8px; flex-wrap: wrap;">
                <span class="intent-chip">📋 Personal Tax</span>
                <span class="intent-chip">🏢 Business Tax</span>
                <span class="intent-chip">📊 Tax Planning</span>
                <span class="intent-chip">📄 Trust Docs</span>
                <span class="intent-chip">🏦 SMSF</span>
                <span class="intent-chip">❓ Support</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

# Display chat messages
for i, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"], avatar="🧑‍💻" if msg["role"] == "user" else "🧭"):
        # Research mode: render styled confidence components
        if msg["role"] == "assistant" and st.session_state.session_mode == "research":
            render_research_message(msg["content"], st)
        else:
            st.markdown(msg["content"])
        # Show intent for AI messages
        if msg["role"] == "assistant" and i < len(st.session_state.intents):
            intent_idx = sum(1 for m in st.session_state.messages[:i+1] if m["role"] == "assistant") - 1
            if 0 <= intent_idx < len(st.session_state.intents):
                st.markdown(
                    f'<span class="intent-chip">🎯 {st.session_state.intents[intent_idx]}</span>',
                    unsafe_allow_html=True,
                )


# ──────────────────────────────────────────────
# Handle pending quick topic messages
# ──────────────────────────────────────────────
if "pending_message" in st.session_state:
    pending = st.session_state.pending_message
    del st.session_state.pending_message

    # Add user message
    st.session_state.messages.append({"role": "user", "content": pending})

    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(pending)

    # Process with agent
    with st.chat_message("assistant", avatar="🧭"):
        message_placeholder = st.empty()
        
        # Async stream handler
        async def process_stream_quick():
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            input_state = {
                "messages": [("user", pending)],
                "intent": "",
                "session_mode": st.session_state.session_mode,
                "user_info": {},
                "document_result": None,
                "retrieved_context": "",
                "sources": [],
            }
            
            full_response = ""
            detected_intent = "general_chat"
            
            try:
                # Use astream_events to get real-time tokens
                async for event in compass_agent.astream_events(input_state, config, version="v2"):
                    # Capture token streams from the LLM (only from reasoning_node)
                    node_name = event.get("metadata", {}).get("langgraph_node", "")
                    if event["event"] == "on_chat_model_stream" and node_name == "reasoning_node":
                        raw = event["data"]["chunk"].content
                        # Anthropic may return str or list of content blocks
                        if isinstance(raw, list):
                            chunk = "".join(
                                block.get("text", "") if isinstance(block, dict) else str(block)
                                for block in raw
                            )
                        else:
                            chunk = raw or ""
                        if chunk:
                            full_response += chunk
                            message_placeholder.markdown(full_response + "▌")
                            
                    # Capture the intent from the router node
                    elif event["event"] == "on_chain_end" and event["name"] == "intent_router":
                        if "intent" in event["data"].get("output", {}):
                            detected_intent = event["data"]["output"]["intent"]
                            
                # Final render without the cursor
                if not full_response:
                    full_response = "I apologise, I was unable to generate a response. Please try again."

                # Research mode: render with styled confidence components
                if st.session_state.session_mode == "research":
                    parsed = parse_research_response(full_response)
                    if parsed["confidence_score"] is not None:
                        header_html = render_research_header(parsed)
                        message_placeholder.empty()
                        st.markdown(header_html, unsafe_allow_html=True)
                        st.markdown(parsed["clean_content"])
                    else:
                        message_placeholder.markdown(full_response)
                else:
                    message_placeholder.markdown(full_response)
                
                # Show intent chip
                st.session_state.intents.append(detected_intent)
                st.markdown(
                    f'<span class="intent-chip">🎯 {detected_intent}</span>',
                    unsafe_allow_html=True,
                )
                
                # Save to history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": full_response,
                })
                
            except Exception as e:
                error_msg = f"❌ **Error:** {str(e)}"
                message_placeholder.error(error_msg)
                logger.error(f"Agent error: {e}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg,
                })
                st.session_state.intents.append("error")

        # Run the async stream
        run_async(process_stream_quick())

    st.rerun()


# ──────────────────────────────────────────────
# Chat input
# ──────────────────────────────────────────────
if prompt := st.chat_input("Ask Tax Compass about Australian tax law..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(prompt)

    # Process with agent
    with st.chat_message("assistant", avatar="🧭"):
        message_placeholder = st.empty()
        
        # Async stream handler
        async def process_stream():
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            input_state = {
                "messages": [("user", prompt)],
                "intent": "",
                "session_mode": st.session_state.session_mode,
                "user_info": {},
                "document_result": None,
                "retrieved_context": "",
                "sources": [],
            }
            
            full_response = ""
            detected_intent = "general_chat"
            
            try:
                # Use astream_events to get real-time tokens
                async for event in compass_agent.astream_events(input_state, config, version="v2"):
                    # Capture token streams from the LLM (only from reasoning_node)
                    node_name = event.get("metadata", {}).get("langgraph_node", "")
                    if event["event"] == "on_chat_model_stream" and node_name == "reasoning_node":
                        raw = event["data"]["chunk"].content
                        # Anthropic may return str or list of content blocks
                        if isinstance(raw, list):
                            chunk = "".join(
                                block.get("text", "") if isinstance(block, dict) else str(block)
                                for block in raw
                            )
                        else:
                            chunk = raw or ""
                        if chunk:
                            full_response += chunk
                            message_placeholder.markdown(full_response + "▌")
                            
                    # Capture the intent from the router node
                    elif event["event"] == "on_chain_end" and event["name"] == "intent_router":
                        if "intent" in event["data"].get("output", {}):
                            detected_intent = event["data"]["output"]["intent"]
                            
                # Final render without the cursor
                if not full_response:
                    full_response = "I apologise, I was unable to generate a response. Please try again."

                # Research mode: render with styled confidence components
                if st.session_state.session_mode == "research":
                    parsed = parse_research_response(full_response)
                    if parsed["confidence_score"] is not None:
                        header_html = render_research_header(parsed)
                        message_placeholder.empty()
                        st.markdown(header_html, unsafe_allow_html=True)
                        st.markdown(parsed["clean_content"])
                    else:
                        message_placeholder.markdown(full_response)
                else:
                    message_placeholder.markdown(full_response)
                
                # Show intent chip
                st.session_state.intents.append(detected_intent)
                st.markdown(
                    f'<span class="intent-chip">🎯 {detected_intent}</span>',
                    unsafe_allow_html=True,
                )
                
                # Save to history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": full_response,
                })
                
            except Exception as e:
                error_msg = f"❌ **Error:** {str(e)}"
                message_placeholder.error(error_msg)
                logger.error(f"Agent error: {e}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg,
                })
                st.session_state.intents.append("error")

        # Run the async stream
        run_async(process_stream())

    st.rerun()
