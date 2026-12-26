"""Validated data contracts for the Research Agent (spec section 6)."""
from pydantic import BaseModel, Field


class SearchHit(BaseModel):
    title: str = Field(min_length=1)
    url: str = Field(min_length=1)
    snippet: str = ""
    publisher: str = ""
    published_date: str | None = None


class ResearchSummary(BaseModel):
    summary: str = Field(min_length=1)
    key_findings: list[str] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
    unanswered_questions: list[str] = Field(default_factory=list)
