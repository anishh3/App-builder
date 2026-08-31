import httpx
import streamlit as st

import chat_store

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="AI App Builder", layout="wide")
chat_store.init_db()

if "active_session_id" not in st.session_state:
    st.session_state.active_session_id = None


@st.fragment(run_every=2)
def render_job_status(message_id: int, job_id: str):
    try:
        resp = httpx.get(f"{API_BASE}/status/{job_id}", timeout=5.0)
        data = resp.json()
    except httpx.HTTPError as exc:
        st.status(f"Lost contact with build server ({exc!r})", state="error", expanded=True)
        return

    status = data["status"]
    info = data.get("info") or {}

    if status == "PROGRESS":
        label = f"Running: {info.get('current_agent')}"
        if info.get("retry"):
            label += f" (retry {info['retry']}/{info.get('max_retries')})"
        st.status(label, state="running", expanded=True)
    elif status == "SUCCESS":
        chat_store.finalize_message(
            message_id,
            "SUCCESS",
            content="Your app is ready!",
            execution_output=info.get("execution_output"),
        )
        st.rerun()
    elif status == "FAILURE":
        chat_store.finalize_message(
            message_id,
            "FAILURE",
            content=f"Build failed: {info}",
        )
        st.rerun()
    else:
        st.status(f"Status: {status}", state="running", expanded=True)


with st.sidebar:
    st.title("Chats")
    if st.button("+ New Chat", use_container_width=True):
        st.session_state.active_session_id = None
        st.rerun()

    st.divider()

    for session in chat_store.list_sessions():
        is_active = session["id"] == st.session_state.active_session_id
        if st.button(
            session["title"],
            key=f"sess-{session['id']}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state.active_session_id = session["id"]
            st.rerun()

st.title("AI App Builder")

active_id = st.session_state.active_session_id
pending = chat_store.has_pending_job(active_id) if active_id else False

if active_id:
    for msg in chat_store.get_messages(active_id):
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant" and msg["job_id"] and msg["status"] == "PROGRESS":
                render_job_status(msg["id"], msg["job_id"])
            else:
                st.markdown(msg["content"])
                if msg["execution_output"]:
                    st.markdown(f"[Open generated app]({msg['execution_output']})")
else:
    st.info("Start a new conversation below.")

prompt = st.chat_input("Describe the app you want to build", disabled=pending)

if prompt:
    session_id = active_id
    if session_id is None:
        session_id = chat_store.create_session(prompt)
        st.session_state.active_session_id = session_id

    chat_store.add_message(session_id, "user", prompt)

    with httpx.Client(timeout=10.0) as c:
        job_id = c.post(f"{API_BASE}/generate", json={"prompt": prompt}).json()["job_id"]

    chat_store.add_message(
        session_id,
        "assistant",
        "Starting build...",
        job_id=job_id,
        status="PROGRESS",
    )

    st.rerun()
