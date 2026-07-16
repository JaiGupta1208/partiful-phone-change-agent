"""
Streamlit front end for the Partiful Phone-Number-Change Agent.

Three tabs:
  1. Support Chat  — the user-facing conversation, plus a live "system
     actions" panel showing every mocked API call, guardrail decision, and
     audit event as it happens (captured from the agent's printed output).
  2. System Actions — live mocked API and audit output.
  3. Internal Board — the mock internal database (cases_db.json): every
     case ever opened, its numbers (masked), verification confidence, and
     outcome (committed / escalated / rejected / self-serve).

Run:
    pip install streamlit anthropic
    # PowerShell:  $env:ANTHROPIC_API_KEY="sk-..."
    # macOS/Linux: export ANTHROPIC_API_KEY=sk-...
    streamlit run app.py
"""

import io
import json
import os
from contextlib import redirect_stdout

import streamlit as st

from agent import (
    PartifulPhoneChangeAgent, DEMO_OTP_CODE, CASES_DB_PATH,
    SELF_SERVE_URL, CASE_RESOLVED_MESSAGE,
)

st.set_page_config(page_title="Partiful — Change Phone Number", page_icon="🎉", layout="wide")

# Partiful logo: drop a `partiful_logo.png` next to this file and it renders here.
LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "partiful_logo.png")
if os.path.exists(LOGO_PATH):
    st.image(LOGO_PATH, width=220)
else:
    st.markdown("## 🎉 Partiful")

# ---------------------------------------------------------------------------
# API key + agent bootstrap
# ---------------------------------------------------------------------------

def read_setting(name: str, default: str = "") -> str:
    """Read a value from the environment first, then Streamlit secrets."""
    value = os.environ.get(name, "")
    if value:
        return value
    try:
        return str(st.secrets.get(name, default))
    except Exception:
        return default


api_key = read_setting("ANTHROPIC_API_KEY")
model_name = read_setting("ANTHROPIC_MODEL")

if not api_key:
    api_key = st.sidebar.text_input("Anthropic API key", type="password")
if not api_key:
    st.info("Add ANTHROPIC_API_KEY in Streamlit Secrets, set it as an environment variable, or paste it in the sidebar.")
    st.stop()

if "agent" not in st.session_state:
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    # Capture the session-start prints too
    buf = io.StringIO()
    with redirect_stdout(buf):
        st.session_state.agent = PartifulPhoneChangeAgent(client, model=model_name or None)
    st.session_state.chat = []          # [(role, text)]
    st.session_state.system_log = [buf.getvalue()]

    # Agent opens the conversation
    buf = io.StringIO()
    with redirect_stdout(buf):
        opening = st.session_state.agent.send_user_message(
            "Hi, I need help changing the phone number on my account."
        )
    st.session_state.chat.append(("assistant", opening))
    st.session_state.system_log.append(buf.getvalue())

agent = st.session_state.agent

# ---------------------------------------------------------------------------
# Sidebar: demo cheat sheet + reset
# ---------------------------------------------------------------------------

with st.sidebar:
    if os.path.exists(LOGO_PATH):
        st.image(LOGO_PATH, width=160)
    st.markdown("### Demo Data")
    st.markdown(
        f"""
| For | Type |
|---|---|
| Old number on file | `+1-555-014-3322` |
| Any new number | e.g. `+1-555-889-2041` |
| Taken number (conflict) | `+1-555-000-7777` |
| OTP code | `{DEMO_OTP_CODE}` |
| Clean ID | `id_clean_match` |
| Blurry ID (escalates) | `id_gray_zone` |
| Wrong-name ID (escalates) | `id_name_mismatch` |
| Forged ID (rejects) | `id_forgery` |
| Final confirmation | `YES` |
"""
    )
    st.markdown("Demo accounts: **Jess** (`usr_20417`, +1-555-014-3322) · **Jai** (`usr_31882`, +1-555-014-8890)")
    if st.button("🔄 New session"):
        for k in ("agent", "chat", "system_log"):
            st.session_state.pop(k, None)
        st.rerun()

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

tab_chat, tab_sys, tab_board = st.tabs(["💬 Support Chat", "⚙️ System Actions", "🗂️ Internal Board"])

with tab_chat:
    st.subheader("Change your phone number")
    for role, text in st.session_state.chat:
        with st.chat_message(role):
            st.markdown(text)

    if agent.state.resolved:
        # Terminal state: chat input is removed entirely — no further turns
        # reach the model and no further tools can run.
        if agent.state.outcome == "self_serve_redirect":
            st.link_button("Open Partiful’s phone-number-change instructions", SELF_SERVE_URL)
            st.caption("No account change was made by the agent.")
        st.success(CASE_RESOLVED_MESSAGE)
    else:
        user_msg = st.chat_input("Type your reply…")
        if user_msg:
            st.session_state.chat.append(("user", user_msg))
            buf = io.StringIO()
            with redirect_stdout(buf):
                reply = agent.send_user_message(user_msg)
            st.session_state.chat.append(("assistant", reply))
            st.session_state.system_log.append(buf.getvalue())
            st.rerun()

with tab_sys:
    st.subheader("⚙️ System actions (live)")
    st.caption("Every mocked API call, guardrail decision, and audit event — printed, not executed, per the brief.")
    log_text = "\n".join(x for x in st.session_state.system_log if x.strip())
    st.code(log_text or "(nothing yet)", language="text")
    if agent.state.guardrail_blocks:
        st.error(f"Deterministic gate blocked the model {agent.state.guardrail_blocks} time(s) this session.")

with tab_board:
    st.subheader("Internal board — phone-number-change cases")
    st.caption("Mock of the internal database a support lead would review. One row per case.")
    rows = []
    if os.path.exists(CASES_DB_PATH):
        with open(CASES_DB_PATH) as f:
            rows = json.load(f)

    if not rows:
        st.info("No cases yet — run a conversation in the Support Chat tab.")
    else:
        # Newest first
        rows = list(reversed(rows))
        counts = {}
        for r in rows:
            counts[r["status"]] = counts.get(r["status"], 0) + 1

        cols = st.columns(len(counts) or 1)
        for (status, n), c in zip(sorted(counts.items()), cols):
            c.metric(status.replace("_", " "), n)

        st.dataframe(
            rows,
            use_container_width=True,
            column_order=["case_id", "opened_at", "account", "old_number",
                          "requested_new_number", "verification_confidence",
                          "status", "outcome_reason", "closed_at"],
        )
        st.download_button("Download cases as JSON",
                           data=json.dumps(rows, indent=2),
                           file_name="cases_db.json")
