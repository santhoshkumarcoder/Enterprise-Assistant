"""Shared workflow state. Reducers stop parallel tasks overwriting each other."""
import operator
from typing import Annotated, TypedDict


def merge_dicts(left: dict, right: dict) -> dict:
    return {**(left or {}), **(right or {})}


def take_latest(left: str, right: str) -> str:
    """Parallel tasks in the same step may both touch this; either write is fine."""
    return right


class WorkflowState(TypedDict, total=False):
    execution_id: str
    request_id: str
    conversation_id: str | None
    user_context: dict
    user_request: str
    clarifications: Annotated[list[dict], operator.add]
    intent: str
    task_plan: list[dict]
    current_task_id: str | None
    ready_task_ids: list[str]
    agent_results: Annotated[dict, merge_dicts]      # keyed by task_id
    retry_counts: Annotated[dict, merge_dicts]       # keyed by task_id
    errors: Annotated[list[dict], operator.add]
    sources: Annotated[list[dict], operator.add]
    token_usage: Annotated[int, operator.add]
    step_count: Annotated[int, operator.add]
    status: str
    clarification_question: str | None
    final_answer: str | None
    created_at: str
    updated_at: Annotated[str, take_latest]
