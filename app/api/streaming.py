"""Maps graph.stream(stream_mode="updates") chunks to the SSE events spec
12.4 requires: plan_created, task_started, task_finished, answer_token,
clarification_needed, error, and done. Events carry safe summaries only,
never prompts, secrets, or raw agent payloads (spec 12.4).

answer_token replays the already-composed final answer in word-sized
chunks: respond() must run status/fallback/limitations logic once,
synchronously, to stay identical to the non-streaming path. Real
provider-level token streaming is available separately via
LLM.compose_stream for callers invoking the model directly.
"""
from collections.abc import Iterator

from ..graph import Assistant
from ..models import UserContext, UserRequest


def events_for_update(update: dict) -> list[dict]:
    events = []
    for err in update.get("errors") or []:
        events.append({"event": "error", "data": err})
    if update.get("task_plan") is not None:
        events.append({"event": "plan_created",
                        "data": {"intent": update.get("intent"),
                                 "tasks": [{"task_id": t["task_id"], "agent": t["agent"],
                                            "task": t["task"], "depends_on": t["depends_on"]}
                                           for t in update["task_plan"]]}})
    question = update.get("clarification_question")
    if question:
        events.append({"event": "clarification_needed", "data": {"question": question}})
    for task_id in update.get("ready_task_ids") or []:
        events.append({"event": "task_started", "data": {"task_id": task_id}})
    for task_id, result in (update.get("agent_results") or {}).items():
        events.append({"event": "task_finished", "data": {"task_id": task_id, **result}})
    if update.get("final_answer") is not None:
        for word in update["final_answer"].split(" "):
            events.append({"event": "answer_token", "data": {"token": word + " "}})
        events.append({"event": "done",
                        "data": {"status": update.get("status"),
                                 "answer": update["final_answer"]}})
    return events


def stream_execution(assistant: Assistant, request: UserRequest,
                      user: UserContext) -> Iterator[dict]:
    for execution_id, update in assistant.stream(request, user):
        for event in events_for_update(update):
            event["execution_id"] = execution_id
            yield event
