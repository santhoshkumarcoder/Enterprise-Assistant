"""Validated data contracts for the SQL Agent (spec section 7)."""
from typing import Any

from pydantic import BaseModel, Field


class SqlDraft(BaseModel):
    sql: str = Field(min_length=1)
    assumptions: list[str] = Field(default_factory=list)


class QueryResult(BaseModel):
    columns: list[str] = Field(default_factory=list)
    rows: list[list[Any]] = Field(default_factory=list)
    row_count: int = 0
    truncated: bool = False
    duration_ms: int = 0
