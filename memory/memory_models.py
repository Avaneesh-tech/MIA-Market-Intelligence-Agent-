from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class MemoryType(StrEnum):
    EVENT = "event"
    BRIEFING = "briefing"
    HISTORICAL_OUTCOME = "historical_outcome"
    RESEARCH_NOTE = "research_note"
    ANALYST_CONCLUSION = "analyst_conclusion"


class MemoryRecord(BaseModel):
    id: str
    memory_type: MemoryType
    text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    event_id: str | None = None
    entity_ids: list[int] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    portfolio_id: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemorySearchResult(BaseModel):
    id: str
    score: float
    memory_type: MemoryType
    text: str
    event_id: str | None = None
    entity_ids: list[int] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    portfolio_id: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
