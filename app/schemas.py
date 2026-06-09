"""
Request / response schemas.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal
from datetime import datetime


# ── Users ────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    id: str = Field(..., min_length=1, max_length=64, description="Caller-supplied stable user ID")
    name: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    id: str
    name: str
    created_at: str


# ── Events ───────────────────────────────────────────────────────────────────

EventType = Literal["read_start", "read_end", "browse"]

VALID_CATEGORIES = {
    "tech", "science", "news", "health", "finance",
    "entertainment", "sports", "politics", "education", "other",
}

class EventIn(BaseModel):
    user_id: str
    event_type: EventType
    category: Optional[str] = None
    title: Optional[str] = None
    url: Optional[str] = None
    duration_sec: Optional[int] = Field(None, ge=0)
    completed: bool = False
    occurred_at: Optional[str] = None          # defaults to server-now if omitted

    @field_validator("category")
    @classmethod
    def validate_category(cls, v):
        if v and v not in VALID_CATEGORIES:
            raise ValueError(f"category must be one of {sorted(VALID_CATEGORIES)}")
        return v


class EventOut(BaseModel):
    id: int
    user_id: str
    event_type: str
    category: Optional[str]
    title: Optional[str]
    duration_sec: Optional[int]
    completed: bool
    occurred_at: str


class BatchEventsIn(BaseModel):
    events: list[EventIn] = Field(..., min_length=1, max_length=500)


# ── Insights ─────────────────────────────────────────────────────────────────

class RuleStats(BaseModel):
    total_events: int
    total_read_sessions: int
    completion_rate_pct: float
    avg_session_duration_sec: float
    peak_hour: Optional[int]                   # 0-23
    peak_hour_label: Optional[str]
    top_category: Optional[str]
    category_distribution: dict[str, int]
    longest_streak_days: int
    active_days: int
    avg_daily_sessions: float
    late_night_pct: float                      # % of events after 22:00
    weekend_vs_weekday_ratio: float


class InsightOut(BaseModel):
    user_id: str
    user_name: str
    stats: RuleStats
    narrative: str                             # LLM-generated personalised text
    generated_at: str
    from_cache: bool = False
