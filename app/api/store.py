"""In-memory conversation and feedback stores. Scoped per user so one
user's history is never visible to another (spec 15: access controls on
every request). Not persisted; lost on restart (see README known limits).
"""
import uuid
from datetime import datetime, timezone


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ConversationStore:
    def __init__(self):
        self._by_user: dict[str, dict[str, dict]] = {}

    def record(self, user_id: str, execution_id: str, conversation_id: str | None,
               message: str, state: dict) -> None:
        conversation_id = conversation_id or execution_id
        conversations = self._by_user.setdefault(user_id, {})
        conversation = conversations.setdefault(
            conversation_id, {"conversation_id": conversation_id, "messages": []})
        conversation["messages"].append({
            "execution_id": execution_id, "message": message,
            "status": state.get("status"), "final_answer": state.get("final_answer"),
            "updated_at": state.get("updated_at")})

    def list_for_user(self, user_id: str) -> list[dict]:
        return list(self._by_user.get(user_id, {}).values())


class FeedbackStore:
    def __init__(self):
        self._items: list[dict] = []

    def add(self, user_id: str, execution_id: str, helpful: bool,
             comment: str | None = None) -> dict:
        item = {"feedback_id": str(uuid.uuid4()), "user_id": user_id,
                "execution_id": execution_id, "helpful": helpful,
                "comment": comment, "created_at": now()}
        self._items.append(item)
        return item
