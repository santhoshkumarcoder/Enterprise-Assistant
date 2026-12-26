"""Try the workflow in a terminal:  python -m app.cli [--mock]"""
import logging
import sys
import uuid

from .agents.factory import build_agents
from .config import load_settings
from .graph import Assistant
from .llm import FakeLLM, OpenAILLM
from .models import UserContext, UserRequest


def main():
    settings = load_settings()
    logging.basicConfig(format="%(levelname)s %(message)s")
    logging.getLogger("assistant").setLevel(settings.log_level)
    offline = "--mock" in sys.argv
    llm = FakeLLM() if offline else OpenAILLM(settings)
    agents = build_agents(settings, offline=offline)
    assistant = Assistant(llm, settings, agents=agents)
    user = UserContext(user_id="demo-user")  # replaced by real login in Phase 5
    print("Type a request, or 'exit'.")
    while (message := input("\nYou: ").strip()) != "exit":
        if not message:
            continue
        try:
            state = assistant.start(
                UserRequest(request_id=str(uuid.uuid4()), message=message), user)
            while state["status"] == "needs_clarification":
                reply = input(f"Assistant: {state['clarification_question']}\nYou: ")
                state = assistant.resume(state["execution_id"], reply, user)
        except ValueError as exc:
            print(exc)
            continue
        print(f"Assistant: {state['final_answer']}\n[status: {state['status']}]")


if __name__ == "__main__":
    main()
