import streamlit as st
import time
from dotenv import load_dotenv
from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question

load_dotenv()

# ─── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="MeetingMind",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Outfit:wght@400;600;700;800&family=JetBrains+Mono:wght@400&display=swap');

/* ── Root Variables ── */
:root {
    --bg-color: #09090b;
    --text-main: #f8fafc;
    --text-muted: #94a3b8;
    --accent-primary: #6366f1;
    --accent-secondary: #0ea5e9;
    --card-bg: rgba(255, 255, 255, 0.03);
    --card-border: rgba(255, 255, 255, 0.08);
}

/* ── Global Styles ── */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: var(--bg-color) !important;
    color: var(--text-main) !important;
}

/* Ambient Background Glow */
.stApp {
    background: radial-gradient(circle at 15% 50%, rgba(99, 102, 241, 0.08), transparent 25%),
                radial-gradient(circle at 85% 30%, rgba(14, 165, 233, 0.08), transparent 25%),
                var(--bg-color) !important;
}

/* ── Typography ── */
h1, h2, h3, h4, h5, h6, .hero-title {
    font-family: 'Outfit', sans-serif !important;
}

.hero-title {
    font-size: clamp(2.5rem, 5vw, 4rem);
    font-weight: 800;
    line-height: 1.1;
    letter-spacing: -0.02em;
    background: linear-gradient(135deg, #ffffff 0%, #a5b4fc 50%, #7dd3fc 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.5rem;
}

.hero-sub {
    font-size: 1.1rem;
    color: var(--text-muted);
    font-weight: 400;
    letter-spacing: 0.02em;
    margin-bottom: 2rem;
}

/* ── Glassmorphism Cards ── */
.glass-card {
    background: var(--card-bg);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid var(--card-border);
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
    transition: transform 0.2s ease, border-color 0.2s ease;
}

.glass-card:hover {
    border-color: rgba(99, 102, 241, 0.3);
    transform: translateY(-2px);
}

.card-header {
    font-family: 'Outfit', sans-serif;
    font-size: 1rem;
    font-weight: 600;
    color: #e2e8f0;
    margin-bottom: 1rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    border-bottom: 1px solid var(--card-border);
    padding-bottom: 0.5rem;
}

.card-body {
    font-size: 0.95rem;
    line-height: 1.6;
    color: #cbd5e1;
}

/* ── Badges ── */
.badge {
    display: inline-flex;
    align-items: center;
    padding: 0.35rem 0.8rem;
    border-radius: 99px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    font-family: 'Outfit', sans-serif;
}

.badge-indigo { background: rgba(99,102,241,0.15); color: #818cf8; border: 1px solid rgba(99,102,241,0.3); }
.badge-teal   { background: rgba(20,184,166,0.15); color: #2dd4bf; border: 1px solid rgba(20,184,166,0.3); }

/* ── Inputs & Buttons ── */
.stTextInput > div > div > input, .stSelectbox > div > div {
    background: rgba(255,255,255,0.03) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 10px !important;
    color: var(--text-main) !important;
}

.stTextInput > div > div > input:focus {
    border-color: var(--accent-primary) !important;
    box-shadow: 0 0 0 1px var(--accent-primary) !important;
}

.stButton > button {
    background: linear-gradient(135deg, var(--accent-primary), #4f46e5) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-family: 'Outfit', sans-serif !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    padding: 0.5rem 1.5rem !important;
    transition: all 0.2s ease !important;
}

.stButton > button:hover {
    box-shadow: 0 8px 20px rgba(99, 102, 241, 0.3) !important;
    transform: translateY(-1px) !important;
}

.stButton > button[kind="secondary"] {
    background: transparent !important;
    border: 1px solid var(--card-border) !important;
    color: var(--text-muted) !important;
}

/* ── Status Stepper ── */
.step-container {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.6rem 0.5rem;
    font-size: 0.85rem;
    font-family: 'Outfit', sans-serif;
    color: var(--text-muted);
}
.step-dot {
    width: 10px; height: 10px;
    border-radius: 50%;
    transition: all 0.3s ease;
}
.dot-pending { background: rgba(255,255,255,0.1); }
.dot-active  { background: #38bdf8; box-shadow: 0 0 10px #38bdf8; animation: pulse 1.5s infinite; }
.dot-done    { background: #34d399; box-shadow: 0 0 10px rgba(52,211,153,0.4); }

@keyframes pulse {
    0%, 100% { transform: scale(1); opacity: 1; }
    50%      { transform: scale(1.3); opacity: 0.7; }
}

/* ── Tabs Styling ── */
.stTabs [data-baseweb="tab-list"] {
    background-color: transparent;
    border-bottom: 1px solid var(--card-border);
    gap: 2rem;
}
.stTabs [data-baseweb="tab"] {
    font-family: 'Outfit', sans-serif;
    font-weight: 600;
    color: var(--text-muted);
    padding-bottom: 1rem;
}
.stTabs [aria-selected="true"] {
    color: var(--text-main) !important;
    border-bottom-color: var(--accent-primary) !important;
}

/* ── Native Chat Styling Overrides ── */
[data-testid="stChatMessage"] {
    background: transparent !important;
    border-radius: 12px;
    padding: 1rem;
}
[data-testid="stChatMessage"]:nth-child(even) {
    background: rgba(255, 255, 255, 0.02) !important;
}
</style>
""", unsafe_allow_html=True)

# ─── Session State Init ──────────────────────────────────────────────────────────
for key, default in {
    "result": None,
    "chat_history": [],
    "processing": False,
    "pipeline_done": False,
    "pipeline_steps": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ─── Helpers ────────────────────────────────────────────────────────────────────
def step_status(steps: dict, key: str) -> str:
    s = steps.get(key, "pending")
    if s == "active":  return "dot-active"
    if s == "done":    return "dot-done"
    return "dot-pending"

def render_step_bar(label: str, key: str, icon: str):
    css = step_status(st.session_state.pipeline_steps, key)
    color = "#e2e8f0" if css in ["dot-active", "dot-done"] else "var(--text-muted)"
    st.markdown(f"""
    <div class="step-container" style="color: {color};">
        <div class="step-dot {css}"></div>
        <span>{icon} {label}</span>
    </div>""", unsafe_allow_html=True)

# ─── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="hero-title" style="font-size:1.8rem;">✨ MeetingMind</div>', unsafe_allow_html=True)
    st.markdown('<div style="font-family:\'Outfit\'; color:var(--text-muted); margin-bottom: 2rem;">Capture. Analyze. Ask..</div>', unsafe_allow_html=True)
    
    st.markdown('<span class="badge badge-indigo" style="margin-bottom:0.5rem">ADD Source</span>', unsafe_allow_html=True)
    source = st.text_input("YouTube URL or File Path", placeholder="https://youtube.com/watch?v=...", label_visibility="collapsed")
    
    language = st.selectbox("Transcription Language", ["English", "Hinglish"], index=0)
    
    st.write("") # Spacer
    run_btn = st.button("Process Video ", use_container_width=True)

    if st.session_state.pipeline_done or st.session_state.pipeline_steps:
        st.markdown("<br><hr style='border-color: rgba(255,255,255,0.08);'>", unsafe_allow_html=True)
        st.markdown('<span class="badge badge-teal" style="margin-bottom:1rem">Engine Status</span>', unsafe_allow_html=True)
        for step, icon, label in [
            ("audio",      "🌊", "Extract Audio"),
            ("transcript", "📝", "Generate Transcript"),
            ("title",      "🏷️", "Synthesize Title"),
            ("summary",    "🧠", "Analyze Content"),
            ("extract",    "🎯", "Extract Insights"),
            ("rag",        "⚡", "Initialize AI Chat"),
        ]:
            render_step_bar(label, step, icon)

# ─── Main Area ──────────────────────────────────────────────────────────────────
if not st.session_state.result:
    # Empty State Landing
    st.markdown("""
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:70vh;text-align:center">
        <div class="hero-title">Understand Every Conversation.</div>
        <div class="hero-sub" style="max-width:500px; margin: 0 auto 2rem auto;">
            Transform hours of video into actionable summaries, decisions, and a conversational knowledge base in minutes.
        </div>
        <div style="display:flex;gap:1rem;flex-wrap:wrap;justify-content:center">
            <span class="badge badge-indigo">Transcription</span>
            <span class="badge badge-teal">Action Extraction</span>
            <span class="badge badge-indigo">RAG Chat</span>
        </div>
    </div>""", unsafe_allow_html=True)

# ── Run Pipeline ────────────────────────────────────────────────────────────────
if run_btn:
    if not source.strip():
        st.toast("Please enter a valid URL or file path.", icon="⚠️")
    else:
        st.session_state.pipeline_done = False
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.pipeline_steps = {}

        progress_placeholder = st.empty()

        def update_step(key, state):
            st.session_state.pipeline_steps[key] = state

        try:
            with progress_placeholder.container():
                st.info("Processing initialized. Monitor engine status in sidebar...")

            update_step("audio", "active")
            chunks = process_input(source)
            update_step("audio", "done")

            update_step("transcript", "active")
            transcript = transcribe_all(chunks, language.lower())
            update_step("transcript", "done")

            update_step("title", "active")
            title = generate_title(transcript)
            update_step("title", "done")

            update_step("summary", "active")
            summary = summarize(transcript)
            update_step("summary", "done")

            update_step("extract", "active")
            action_items  = extract_action_items(transcript)
            decisions     = extract_key_decisions(transcript)
            questions     = extract_questions(transcript)
            update_step("extract", "done")

            update_step("rag", "active")
            rag_chain = build_rag_chain(transcript)
            update_step("rag", "done")

            st.session_state.result = {
                "title": title,
                "transcript": transcript,
                "summary": summary,
                "action_items": action_items,
                "key_decisions": decisions,
                "open_questions": questions,
                "rag_chain": rag_chain,
            }
            st.session_state.pipeline_done = True
            progress_placeholder.empty()
            st.toast("Analysis Complete!", icon="✅")
            time.sleep(0.5)
            st.rerun()

        except Exception as e:
            for k in ["audio","transcript","title","summary","extract","rag"]:
                if st.session_state.pipeline_steps.get(k) == "active":
                    st.session_state.pipeline_steps[k] = "pending"
            progress_placeholder.error(f"Execution Failed: {e}")

# ── Results ──────────────────────────────────────────────────────────────────────
if st.session_state.result:
    r = st.session_state.result

    # Header section
    st.markdown(f'<div class="hero-title" style="font-size:2.5rem;">{r["title"]}</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # Tabs for organized content presentation
    tab_overview, tab_insights, tab_transcript = st.tabs(["📊 Executive Summary", "🎯 Key Insights", "📝 Full Transcript"])

    with tab_overview:
        st.markdown(f"""
        <div class="glass-card">
            <div class="card-header">✨ Meeting Summary</div>
            <div class="card-body" style="font-size: 1.05rem;">{r['summary']}</div>
        </div>""", unsafe_allow_html=True)

    with tab_insights:
        c1, c2, c3 = st.columns(3, gap="medium")
        with c1:
            st.markdown(f"""
            <div class="glass-card" style="height: 100%;">
                <div class="card-header">🚀 Action Items</div>
                <div class="card-body">{r['action_items']}</div>
            </div>""", unsafe_allow_html=True)
        with c2:
            st.markdown(f"""
            <div class="glass-card" style="height: 100%;">
                <div class="card-header">⚖️ Decisions</div>
                <div class="card-body">{r['key_decisions']}</div>
            </div>""", unsafe_allow_html=True)
        with c3:
            st.markdown(f"""
            <div class="glass-card" style="height: 100%;">
                <div class="card-header">❓ Open Questions</div>
                <div class="card-body">{r['open_questions']}</div>
            </div>""", unsafe_allow_html=True)

    with tab_transcript:
        st.markdown(f"""
        <div class="glass-card" style="max-height: 500px; overflow-y: auto;">
            <div class="card-body" style="white-space: pre-wrap; font-family: 'JetBrains Mono', monospace; font-size: 0.85rem;">{r['transcript']}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br><hr style='border-color: rgba(255,255,255,0.08);'><br>", unsafe_allow_html=True)

    # ── RAG Chat (Native Streamlit Components) ─────────────────────────────────
    st.markdown('<div style="font-family:\'Outfit\'; font-size:1.5rem; font-weight:700; margin-bottom:1rem;">💬Ask Questions</div>', unsafe_allow_html=True)

    # Display chat messages from history on app rerun
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # React to user input
    if prompt := st.chat_input("Ask a question about the meeting..."):
        # Display user message in chat message container
        st.chat_message("user").markdown(prompt)
        # Add user message to chat history
        st.session_state.chat_history.append({"role": "user", "content": prompt})

        # Generate and display assistant response
        with st.chat_message("assistant"):
            with st.spinner("Analyzing context..."):
                response = ask_question(r["rag_chain"], prompt)
            st.markdown(response)
            
        # Add assistant response to chat history
        st.session_state.chat_history.append({"role": "assistant", "content": response})

    if st.session_state.chat_history:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Clear Conversation", type="secondary"):
            st.session_state.chat_history = []
            st.rerun()