import streamlit as st
import traceback
import time
from dotenv import load_dotenv

# 1. MUST BE THE FIRST STREAMLIT COMMAND
st.set_page_config(
    page_title="AI Video Assistant",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_dotenv()

# 2. Core Module Imports
try:
    from utils.audio_processor import process_input
    from core.transcriber import transcribe_all
    from core.summarizer import summarize, generate_title
    from core.extractor import extract_action_items, extract_key_decisions, extract_questions
    from core.rag_engine import build_rag_chain, ask_question
except Exception as import_error:
    st.error(f"Import Error: {import_error}")
    st.code(traceback.format_exc())
    st.stop()

# 3. Minimal CSS
st.markdown("""
<style>
.step-container {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.4rem 0.2rem;
    font-size: 0.85rem;
}
.step-dot {
    width: 10px; height: 10px;
    border-radius: 50%;
}
.dot-pending { background: #ccc; }
.dot-active  { background: #38bdf8; }
.dot-done    { background: #34d399; }
.card {
    border: 1px solid #444;
    border-radius: 10px;
    padding: 1rem;
    margin-bottom: 1rem;
}
.card-header {
    font-weight: 600;
    margin-bottom: 0.5rem;
}
</style>
""", unsafe_allow_html=True)


# 4. Helpers
def step_status(steps: dict, key: str) -> str:
    s = steps.get(key, "pending")
    if s == "active":
        return "dot-active"
    if s == "done":
        return "dot-done"
    return "dot-pending"


def render_step_bar(label: str, key: str, icon: str):
    css = step_status(st.session_state.pipeline_steps, key)
    st.markdown(
        f"""
        <div class="step-container">
            <div class="step-dot {css}"></div>
            <span>{icon} {label}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# 5. Session State Initialization
for key, default in {
    "result": None,
    "chat_history": [],
    "pipeline_steps": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# 6. Sidebar
with st.sidebar:
    st.title("✨ AI Video")
    st.caption("Meeting Intelligence Studio")

    source = st.text_input(
        "YouTube URL or File Path",
        placeholder="https://youtube.com/watch?v=...",
    )

    language = st.selectbox("Transcription Language", ["English", "Hinglish"], index=0)

    run_btn = st.button("Process Video 🚀", use_container_width=True, key="process_btn")

    if st.session_state.result or st.session_state.pipeline_steps:
        st.divider()
        st.caption("Engine Status")
        for step, icon, label in [
            ("audio", "🌊", "Extract Audio"),
            ("transcript", "📝", "Generate Transcript"),
            ("title", "🏷️", "Synthesize Title"),
            ("summary", "🧠", "Analyze Content"),
            ("extract", "🎯", "Extract Insights"),
            ("rag", "⚡", "Initialize AI Chat"),
        ]:
            render_step_bar(label, step, icon)

# 7. Pipeline Execution
if run_btn:
    if not source.strip():
        st.toast("Please enter a valid URL or file path.", icon="⚠️")
    else:
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.pipeline_steps = {}

        progress_placeholder = st.empty()

        try:
            with progress_placeholder.container():
                st.info("Processing initialized. Monitoring engine status in sidebar...")

            st.session_state.pipeline_steps["audio"] = "active"
            chunks = process_input(source)
            st.session_state.pipeline_steps["audio"] = "done"

            st.session_state.pipeline_steps["transcript"] = "active"
            transcript = transcribe_all(chunks, language.lower())
            st.session_state.pipeline_steps["transcript"] = "done"

            st.session_state.pipeline_steps["title"] = "active"
            title = generate_title(transcript)
            st.session_state.pipeline_steps["title"] = "done"

            st.session_state.pipeline_steps["summary"] = "active"
            summary = summarize(transcript)
            st.session_state.pipeline_steps["summary"] = "done"

            st.session_state.pipeline_steps["extract"] = "active"
            action_items = extract_action_items(transcript)
            decisions = extract_key_decisions(transcript)
            questions = extract_questions(transcript)
            st.session_state.pipeline_steps["extract"] = "done"

            st.session_state.pipeline_steps["rag"] = "active"
            rag_chain = build_rag_chain(transcript)
            st.session_state.pipeline_steps["rag"] = "done"

            st.session_state.result = {
                "title": title,
                "transcript": transcript,
                "summary": summary,
                "action_items": action_items,
                "key_decisions": decisions,
                "open_questions": questions,
                "rag_chain": rag_chain,
            }
            progress_placeholder.empty()
            st.toast("Analysis Complete!", icon="✅")
            time.sleep(0.5)
            st.rerun()

        except Exception as pipeline_error:
            for k in ["audio", "transcript", "title", "summary", "extract", "rag"]:
                if st.session_state.pipeline_steps.get(k) == "active":
                    st.session_state.pipeline_steps[k] = "pending"
            progress_placeholder.error(f"Execution Failed: {pipeline_error}")
            st.code(traceback.format_exc())

# 8. Main Area
if not st.session_state.result:
    st.title("Unlock Meeting Intelligence")
    st.write(
        "Transform hours of video into actionable summaries, decisions, "
        "and a conversational knowledge base in minutes."
    )
    st.write("`Transcription`  `Action Extraction`  `RAG Chat`")

else:
    r = st.session_state.result
    tab_overview, tab_insights, tab_transcript = st.tabs(
        ["📊 Executive Summary", "🎯 Key Insights", "📝 Full Transcript"]
    )

    with tab_overview:
        st.subheader(r.get("title", "Meeting Summary"))
        st.markdown(f'<div class="card"><div class="card-header">✨ Summary</div>{r["summary"]}</div>', unsafe_allow_html=True)

    with tab_insights:
        c1, c2, c3 = st.columns(3, gap="medium")
        with c1:
            st.markdown(f'<div class="card"><div class="card-header">🚀 Action Items</div>{r["action_items"]}</div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="card"><div class="card-header">⚖️ Decisions</div>{r["key_decisions"]}</div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="card"><div class="card-header">❓ Open Questions</div>{r["open_questions"]}</div>', unsafe_allow_html=True)

    with tab_transcript:
        st.text_area("Transcript", value=r["transcript"], height=500, label_visibility="collapsed")

    st.divider()

    # Chat Engine Workspace
    st.subheader("💬 Ask the AI")

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask a question about the meeting..."):
        st.chat_message("user").markdown(prompt)
        st.session_state.chat_history.append({"role": "user", "content": prompt})

        with st.chat_message("assistant"):
            with st.spinner("Analyzing context..."):
                try:
                    response = ask_question(r["rag_chain"], prompt)
                except Exception as chat_error:
                    response = f"Error while answering: {chat_error}"
            st.markdown(response)

        st.session_state.chat_history.append({"role": "assistant", "content": response})

    if st.session_state.chat_history:
        if st.button("Clear Conversation", type="secondary", key="clear_chat_btn"):
            st.session_state.chat_history = []
            st.rerun()