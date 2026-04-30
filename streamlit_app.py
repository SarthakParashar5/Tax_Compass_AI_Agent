"""
Compass AI — Streamlit Testing UI

A premium chat interface for testing the LangGraph agent
while the Next.js frontend + NestJS backend are being built.

Run with:
    streamlit run streamlit_app.py
"""

import uuid
import asyncio
import streamlit as st
from loguru import logger

# ── Must set page config FIRST (before any other st calls) ──
st.set_page_config(
    page_title="Compass AI — Tax Assistant",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Import agent components (after page config) ──
from app.config import validate_config, OLLAMA_MODEL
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
        <div style="font-size: 1.1rem; font-weight: 700; background: linear-gradient(135deg, #6366f1, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">Compass AI</div>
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
        <div class="model-badge">🧪 {OLLAMA_MODEL}</div>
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

    # Quick topic selectors
    st.markdown("""
    <div class="sidebar-card-title" style="margin-bottom: 0.75rem;">⚡ Quick Topics</div>
    """, unsafe_allow_html=True)

    quick_topics = {
        "📋 Personal Tax": "What deductions can I claim for working from home?",
        "🏢 Business Tax": "What are the GST registration requirements for my small business?",
        "📊 Tax Planning": "Compare sole trader vs company structure for tax planning",
        "📄 Trust Documents": "I want to create a new family trust document",
        "🏦 SMSF Documents": "I need to set up a new self-managed super fund",
        "💰 CGT Research": "How is capital gains tax calculated on property sale?",
        "❓ Platform Help": "How do I upload documents to the platform?",
    }

    for label, prompt in quick_topics.items():
        if st.button(label, use_container_width=True, key=f"qt_{label}"):
            st.session_state.pending_message = prompt
            st.rerun()


# ──────────────────────────────────────────────
# Main content
# ──────────────────────────────────────────────

# Hero header
st.markdown("""
<div class="hero-header">
    <p class="hero-title">🧭 Compass AI — Tax Assistant</p>
    <p class="hero-subtitle">LangGraph-powered Australian Tax AI Agent • Testing Console</p>
    <div class="status-badge">
        <div class="status-dot"></div>
        Agent Online
    </div>
</div>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# Chat display
# ──────────────────────────────────────────────
if not st.session_state.messages:
    # Welcome message
    st.markdown("""
    <div style="text-align: center; padding: 3rem 2rem;">
        <div style="font-size: 3rem; margin-bottom: 1rem;">🧭</div>
        <h3 style="color: #f1f5f9; font-weight: 600; margin-bottom: 0.5rem;">Welcome to Compass AI</h3>
        <p style="color: #94a3b8; max-width: 500px; margin: 0 auto; line-height: 1.6;">
            Your Australian tax assistant powered by LangGraph & Ollama.
            Ask me about tax law, deductions, GST, trust documents, SMSF, or anything tax-related.
        </p>
        <div style="margin-top: 1.5rem; display: flex; justify-content: center; gap: 8px; flex-wrap: wrap;">
            <span class="intent-chip">📋 Personal Tax</span>
            <span class="intent-chip">🏢 Business Tax</span>
            <span class="intent-chip">📊 Tax Planning</span>
            <span class="intent-chip">📄 Trust Docs</span>
            <span class="intent-chip">🏦 SMSF</span>
            <span class="intent-chip">💰 CGT</span>
            <span class="intent-chip">❓ Support</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Display chat messages
for i, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"], avatar="🧑‍💻" if msg["role"] == "user" else "🧭"):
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
        with st.spinner("🧠 Compass AI is thinking..."):
            try:
                config = {"configurable": {"thread_id": st.session_state.thread_id}}
                input_state = {
                    "messages": [("user", pending)],
                    "intent": "",
                    "user_info": {},
                    "document_result": None,
                    "retrieved_context": "",
                }

                result = run_async(compass_agent.ainvoke(input_state, config))

                # Extract response
                messages = result.get("messages", [])
                ai_response = ""
                for m in reversed(messages):
                    if hasattr(m, "type") and m.type == "ai" and m.content:
                        ai_response = m.content
                        break

                if not ai_response:
                    ai_response = "I apologise, I was unable to generate a response. Please try again."

                detected_intent = result.get("intent", "general_chat")
                st.session_state.intents.append(detected_intent)

                st.markdown(ai_response)
                st.markdown(
                    f'<span class="intent-chip">🎯 {detected_intent}</span>',
                    unsafe_allow_html=True,
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": ai_response,
                })

            except Exception as e:
                error_msg = f"❌ **Error:** {str(e)}"
                st.error(error_msg)
                logger.error(f"Agent error: {e}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg,
                })
                st.session_state.intents.append("error")

    st.rerun()


# ──────────────────────────────────────────────
# Chat input
# ──────────────────────────────────────────────
if prompt := st.chat_input("Ask Compass AI about Australian tax law..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(prompt)

    # Process with agent
    with st.chat_message("assistant", avatar="🧭"):
        with st.spinner("🧠 Compass AI is thinking..."):
            try:
                config = {"configurable": {"thread_id": st.session_state.thread_id}}
                input_state = {
                    "messages": [("user", prompt)],
                    "intent": "",
                    "user_info": {},
                    "document_result": None,
                    "retrieved_context": "",
                }

                result = run_async(compass_agent.ainvoke(input_state, config))

                # Extract response
                messages = result.get("messages", [])
                ai_response = ""
                for m in reversed(messages):
                    if hasattr(m, "type") and m.type == "ai" and m.content:
                        ai_response = m.content
                        break

                if not ai_response:
                    ai_response = "I apologise, I was unable to generate a response. Please try again."

                detected_intent = result.get("intent", "general_chat")
                st.session_state.intents.append(detected_intent)

                st.markdown(ai_response)
                st.markdown(
                    f'<span class="intent-chip">🎯 {detected_intent}</span>',
                    unsafe_allow_html=True,
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": ai_response,
                })

            except Exception as e:
                error_msg = f"❌ **Error:** {str(e)}"
                st.error(error_msg)
                logger.error(f"Agent error: {e}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg,
                })
                st.session_state.intents.append("error")

    st.rerun()
