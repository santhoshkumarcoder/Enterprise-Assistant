"""LangGraph workflow: supervisor -> dispatch <-> specialist -> response."""
import functools
import logging
import time
import uuid
from datetime import datetime, timezone

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send, interrupt

from .agents.mock import default_agents
from .config import Settings
from .models import AgentInput, AgentResult, ErrorRecord, UserContext, UserRequest
from .state import WorkflowState

log = logging.getLogger("assistant")
MAX_CLARIFICATIONS = 2
TRANSIENT = (TimeoutError, ConnectionError)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def error(code, agent, message, retryable=False, task_id=None) -> dict:
    return ErrorRecord(code=code, agent=agent, message=message,
                       retryable=retryable, task_id=task_id).model_dump()


def trace_node(name):
    """Logs one line per node call: execution/task id and how long it took."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(self, state):
            started = time.perf_counter()
            result = fn(self, state)
            duration_ms = int((time.perf_counter() - started) * 1000)
            log.info("%s node=%s task=%s duration_ms=%s", state["execution_id"], name,
                     state.get("current_task_id"), duration_ms)
            return result
        return wrapper
    return decorator


class Assistant:
    def __init__(self, llm, settings: Settings | None = None, agents: dict | None = None,
                 checkpointer=None):
        self.llm = llm
        self.settings = settings or Settings()
        self.agents = agents or default_agents()
        self.graph = self._build(checkpointer or InMemorySaver())

    # ---- nodes ----
    @trace_node("supervisor")
    def supervisor(self, state: WorkflowState):
        try:
            plan, used = self.llm.plan(state["user_request"], state.get("clarifications", []))
        except Exception as exc:  # safe message to the user, type only in the log
            log.error("%s planning failed: %s", state["execution_id"], type(exc).__name__)
            return {"status": "failed", "step_count": 1, "updated_at": now(),
                    "errors": [error("planning_failed", "supervisor",
                                     "The request could not be planned.")]}
        log.info("%s intent=%s tasks=%s reason=%s", state["execution_id"], plan.intent,
                 [t.agent for t in plan.tasks], plan.reason)
        status = "running"
        if plan.routing_status == "needs_clarification":
            status = "needs_clarification"
        return {"intent": plan.intent, "task_plan": [t.model_dump() for t in plan.tasks],
                "clarification_question": plan.clarification_question,
                "status": status, "token_usage": used, "step_count": 1, "updated_at": now()}

    @trace_node("clarify")
    def clarify(self, state: WorkflowState):
        question = state["clarification_question"]
        answer = interrupt({"question": question})  # pauses until the user replies
        return {"clarifications": [{"question": question, "answer": str(answer)}],
                "status": "running", "step_count": 1}

    @trace_node("dispatch")
    def dispatch(self, state: WorkflowState):
        """Collect every task whose dependencies succeeded; skip blocked ones."""
        results = dict(state.get("agent_results", {}))
        skipped, errors, ready = {}, [], []
        over_limit = state.get("step_count", 0) >= self.settings.max_workflow_steps
        over_budget = state.get("token_usage", 0) >= self.settings.max_tokens_per_request
        pending = [t for t in state.get("task_plan", []) if t["task_id"] not in results]
        progressed = True
        while pending and progressed:
            progressed = False
            for task in list(pending):
                deps = [results.get(d) for d in task["depends_on"]]
                blocked = any(d and d["status"] not in ("success", "partial") for d in deps)
                reason = ("step_limit" if over_limit else "token_budget" if over_budget
                          else "dependency_failed" if blocked else None)
                if reason:
                    err = error(reason, task["agent"], f"Task not run: {reason}.",
                                task_id=task["task_id"])
                    result = AgentResult(
                        agent_name=task["agent"], task_id=task["task_id"], status="failed",
                        summary=f"The {task['agent']} task was not run ({reason}).",
                        error=err).model_dump()
                    results[task["task_id"]] = skipped[task["task_id"]] = result
                    errors.append(err)
                elif all(deps):
                    ready.append(task["task_id"])
                else:
                    continue
                pending.remove(task)
                progressed = True
        return {"ready_task_ids": ready, "agent_results": skipped, "errors": errors,
                "step_count": 1}

    @trace_node("run_task")
    def run_task(self, state: WorkflowState):
        task = next(t for t in state["task_plan"] if t["task_id"] == state["current_task_id"])
        task_id, name = task["task_id"], task["agent"]
        prior = {d: state["agent_results"][d] for d in task["depends_on"]}
        if name == "research":  # internal data must never reach external search
            prior = {k: v for k, v in prior.items() if v["agent_name"] not in ("sql", "rag")}
        data = AgentInput(execution_id=state["execution_id"], task_id=task_id,
                          user_context=state["user_context"],
                          user_request="" if name == "research" else state["user_request"],
                          task_description=task["task"], prior_agent_results=prior)
        started, attempts, errors = time.perf_counter(), 0, []
        while True:
            try:
                result = AgentResult.model_validate(self.agents[name](data))
                break
            except Exception as exc:
                retryable = isinstance(exc, TRANSIENT)
                log.warning("%s %s failed: %s", state["execution_id"], name,
                            type(exc).__name__)
                if retryable and attempts < self.settings.max_retries:
                    attempts += 1
                    time.sleep(0.2 * 2 ** attempts)
                    continue
                err = error("agent_failed", name, f"The {name} agent failed.",
                            retryable, task_id)
                errors.append(err)
                result = AgentResult(agent_name=name, task_id=task_id, status="failed",
                                     summary=f"The {name} agent failed.", error=err)
                break
        result.duration_ms = int((time.perf_counter() - started) * 1000)
        return {"agent_results": {task_id: result.model_dump()},
                "retry_counts": {task_id: attempts}, "errors": errors,
                "sources": [s.model_dump() for s in result.sources],
                "step_count": 1, "updated_at": now()}

    @trace_node("give_up")
    def give_up(self, state: WorkflowState):
        return {"status": "failed",
                "errors": [error("clarification_limit", "supervisor",
                                 "The request is still unclear.")]}

    @trace_node("respond")
    def respond(self, state: WorkflowState):
        if state.get("status") == "failed":
            return {"final_answer": "Sorry, I could not process this request.",
                    "updated_at": now()}
        results = [state["agent_results"][t["task_id"]] for t in state.get("task_plan", [])]
        good = [r for r in results if r["status"] == "success"]
        bad = [r for r in results if r["status"] != "success"]
        status = "completed" if not bad else "failed" if all(
            r["status"] == "failed" for r in results) else "partial"
        used, errors = 0, []
        fallback = "\n".join(f"- {r['summary']}" for r in good)
        if status == "failed":
            answer = "None of the required tasks could be completed."
        elif state.get("token_usage", 0) >= self.settings.max_tokens_per_request:
            answer, status = fallback or "The token limit was reached.", "partial"
        else:
            try:
                answer, used = self.llm.compose(state["user_request"],
                                                state.get("clarifications", []), results)
            except Exception as exc:
                log.error("%s response failed: %s", state["execution_id"], type(exc).__name__)
                answer, status = fallback or "I could not write the answer.", "partial"
                errors.append(error("response_failed", "response",
                                    "The answer could not be written."))
        if bad:  # disclosed in code, so it does not depend on the model
            answer += "\n\nLimitations:\n" + "\n".join(
                f"- {r['agent_name']}: {r['summary']}" for r in bad)
        return {"final_answer": answer, "status": status, "token_usage": used,
                "errors": errors, "updated_at": now()}

    # ---- wiring ----
    def _build(self, checkpointer):
        g = StateGraph(WorkflowState)
        g.add_node("supervisor", self.supervisor)
        g.add_node("clarify", self.clarify)
        g.add_node("dispatch", self.dispatch)
        g.add_node("run_task", self.run_task)
        g.add_node("respond", self.respond)
        g.add_edge(START, "supervisor")

        def after_plan(state):
            if state["status"] == "needs_clarification":
                asked = len(state.get("clarifications", []))
                return "clarify" if asked < MAX_CLARIFICATIONS else "give_up"
            return "respond" if state["status"] == "failed" else "dispatch"

        g.add_node("give_up", self.give_up)
        g.add_edge("give_up", "respond")
        g.add_conditional_edges("supervisor", after_plan,
                                ["clarify", "give_up", "dispatch", "respond"])
        g.add_edge("clarify", "supervisor")

        def route_ready(state):
            ready = state.get("ready_task_ids") or []
            if not ready:
                return "respond"
            return [Send("run_task", {**state, "current_task_id": tid}) for tid in ready]

        g.add_conditional_edges("dispatch", route_ready, ["run_task", "respond"])
        g.add_edge("run_task", "dispatch")
        g.add_edge("respond", END)
        return g.compile(checkpointer=checkpointer)

    # ---- public API ----
    def _config(self, execution_id):
        # hard safety net above the soft step limit used by dispatch
        return {"configurable": {"thread_id": execution_id},
                "recursion_limit": self.settings.max_workflow_steps * 2 + 10}

    def _view(self, execution_id):
        state = dict(self.graph.get_state(self._config(execution_id)).values)
        state["execution_id"] = execution_id
        return state

    def view(self, execution_id: str) -> dict:
        """Public accessor for an execution's current state, e.g. for
        recording conversation history once a streamed run completes."""
        return self._view(execution_id)

    def _initial_state(self, execution_id: str, request: UserRequest,
                        user: UserContext) -> dict:
        if len(request.message) > self.settings.max_message_chars:
            raise ValueError("Message is too long.")
        return {"execution_id": execution_id, "request_id": request.request_id,
                "conversation_id": request.conversation_id, "user_context": user.model_dump(),
                "user_request": request.message, "status": "pending",
                "created_at": now(), "updated_at": now()}

    def start(self, request: UserRequest, user: UserContext) -> dict:
        execution_id = str(uuid.uuid4())
        state = self._initial_state(execution_id, request, user)
        self.graph.invoke(state, self._config(execution_id))
        return self._view(execution_id)

    def stream(self, request: UserRequest, user: UserContext):
        """Like start(), but yields (execution_id, node_state_update) as each
        graph node finishes, for building a live progress feed (spec 12.4)."""
        execution_id = str(uuid.uuid4())
        state = self._initial_state(execution_id, request, user)
        for chunk in self.graph.stream(state, self._config(execution_id),
                                       stream_mode="updates"):
            for node, update in chunk.items():
                if node == "__interrupt__":  # pause signal, not a state update
                    continue
                yield execution_id, update

    def resume(self, execution_id: str, answer: str, user: UserContext) -> dict:
        state = self._view(execution_id)
        if state.get("user_context", {}).get("user_id") != user.user_id:
            raise PermissionError("Unknown execution for this user.")
        if state.get("status") != "needs_clarification":
            raise ValueError("This execution is not waiting for an answer.")
        if not answer.strip() or len(answer) > self.settings.max_message_chars:
            raise ValueError("Answer is empty or too long.")
        self.graph.invoke(Command(resume=answer), self._config(execution_id))
        return self._view(execution_id)
