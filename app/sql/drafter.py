"""Drafts SQL from a natural-language question using the approved schema metadata and
business glossary (spec 7.2, 7.6). A draft is untrusted output until app/sql/validator.py
accepts it; this module never executes anything itself."""
import json
from pathlib import Path
from typing import Protocol

from ..config import Settings
from .models import SqlDraft
from .schema import ALLOWED_TABLES, render_schema_for_prompt

PROMPTS = Path(__file__).parent.parent / "prompts"


class SqlDrafter(Protocol):
    def draft(self, question: str) -> tuple[SqlDraft, int]: ...


def _tokens(msg) -> int:
    return (getattr(msg, "usage_metadata", None) or {}).get("total_tokens", 0)


class OpenAISqlDrafter:
    def __init__(self, settings: Settings):
        from langchain_openai import ChatOpenAI

        self.model = ChatOpenAI(model=settings.openai_model,
                                 timeout=settings.model_timeout_seconds,
                                 max_retries=settings.max_retries)
        self.drafter = self.model.with_structured_output(SqlDraft, method="function_calling",
                                                           include_raw=True)
        system = (PROMPTS / "sql.md").read_text(encoding="utf-8")
        glossary = (PROMPTS / "sql_glossary.md").read_text(encoding="utf-8")
        self.system_prompt = (f"{system}\n\n{glossary}\n\nApproved schema:\n"
                               f"{render_schema_for_prompt()}")

    def draft(self, question: str) -> tuple[SqlDraft, int]:
        messages = [("system", self.system_prompt),
                    ("human", json.dumps({"question": question,
                                           "allowed_tables": ALLOWED_TABLES}))]
        used = 0
        for _ in range(2):  # one repair attempt for invalid output
            out = self.drafter.invoke(messages)
            used += _tokens(out["raw"])
            if out["parsed"] is not None:
                return out["parsed"], used
            messages.append(("human", f"That draft was invalid: {out['parsing_error']}. "
                                       "Return a corrected draft."))
        raise ValueError("model did not return a valid SQL draft")


class FakeSqlDrafter:
    """Offline stand-in: a few keyword rules over the sales schema. Not a real NL-to-SQL
    model; used for tests and the offline demo."""

    def draft(self, question: str) -> tuple[SqlDraft, int]:
        text = question.lower()
        if "revenue" in text or "sales" in text:
            sql = ("SELECT date_trunc('month', o.order_date) AS month, "
                   "SUM(oi.quantity * oi.unit_price) AS revenue "
                   "FROM sales.orders o JOIN sales.order_items oi ON oi.order_id = o.order_id "
                   "WHERE o.status = 'completed' GROUP BY 1 ORDER BY 1")
            assumptions = ["Revenue counts only orders with status = 'completed', per the "
                           "business glossary.",
                           "Grouped by calendar month across all available order history."]
        elif "customer" in text:
            sql = "SELECT customer_id, name, segment FROM sales.customers ORDER BY customer_id"
            assumptions = ["Returned every customer; no date or segment filter was requested."]
        else:
            sql = "SELECT order_id, order_date, status FROM sales.orders ORDER BY order_date DESC"
            assumptions = ["No specific metric was named, so recent orders are listed."]
        return SqlDraft(sql=sql, assumptions=assumptions), 0
