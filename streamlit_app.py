"""Optional internal test screen (spec 12.2): `streamlit run streamlit_app.py`.
Talks to the Assistant directly, not over HTTP, so no FastAPI server needs
to be running."""
import uuid

import streamlit as st

from app.agents.factory import build_agents
from app.config import load_settings
from app.graph import Assistant
from app.llm import FakeLLM, OpenAILLM
from app.models import UserContext, UserRequest

st.set_page_config(page_title="Enterprise Assistant (test screen)")


@st.cache_resource
def get_assistant(offline: bool) -> Assistant:
    settings = load_settings()
    llm = FakeLLM() if offline else OpenAILLM(settings)
    agents = build_agents(settings, offline=offline)
    return Assistant(llm, settings, agents=agents)


st.sidebar.title("Enterprise Assistant")
offline = st.sidebar.checkbox("Offline mode (no API key, keyword rules)", value=True)
user_id = st.sidebar.text_input("User ID", value="demo-user")
if st.sidebar.button("New conversation"):
    st.session_state.messages = []
    st.session_state.pending_execution_id = None

assistant = get_assistant(offline)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_execution_id" not in st.session_state:
    st.session_state.pending_execution_id = None

for role, text in st.session_state.messages:
    st.chat_message(role).write(text)

prompt = st.chat_input("Ask about sales, policy, trends, or code...")
if prompt:
    st.session_state.messages.append(("user", prompt))
    user = UserContext(user_id=user_id)
    try:
        if st.session_state.pending_execution_id:
            state = assistant.resume(st.session_state.pending_execution_id, prompt, user)
        else:
            state = assistant.start(
                UserRequest(request_id=str(uuid.uuid4()), message=prompt), user)
    except (ValueError, PermissionError) as exc:
        st.session_state.messages.append(("assistant", str(exc)))
        st.rerun()

    if state["status"] == "needs_clarification":
        st.session_state.pending_execution_id = state["execution_id"]
        st.session_state.messages.append(("assistant", state["clarification_question"]))
    else:
        st.session_state.pending_execution_id = None
        st.session_state.messages.append(
            ("assistant", f"{state['final_answer']}\n\n_Status: {state['status']}_"))
    st.rerun()
