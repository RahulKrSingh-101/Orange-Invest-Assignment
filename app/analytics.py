"""
Rule-based analytics engine.

Computes deterministic statistics from raw events.  These stats are then
handed to the LLM as structured facts so the narrative is grounded in data,
not hallucinated.

Rules implemented
─────────────────
1.  Completion rate   – fraction of read_end events where completed=1
2.  Peak hour         – hour-of-day with most events
3.  Top category      – most-read content category
4.  Streak            – longest consecutive active days
5.  Late-night ratio  – % events occurring 22:00–05:00
6.  Weekend ratio     – weekend sessions / weekday sessions
7.  Avg session length
8.  Avg daily sessions
"""

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Optional

from app.schemas import RuleStats


def _parse_dt(ts: str) -> datetime:
    """Parse ISO-8601 string; fall back gracefully."""
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return datetime.now(timezone.utc)


def compute_stats(events: list[dict]) -> RuleStats:
    if not events:
        return RuleStats(
            total_events=0,
            total_read_sessions=0,
            completion_rate_pct=0.0,
            avg_session_duration_sec=0.0,
            peak_hour=None,
            peak_hour_label=None,
            top_category=None,
            category_distribution={},
            longest_streak_days=0,
            active_days=0,
            avg_daily_sessions=0.0,
            late_night_pct=0.0,
            weekend_vs_weekday_ratio=0.0,
        )

    total = len(events)
    read_ends = [e for e in events if e["event_type"] == "read_end"]
    completed = [e for e in read_ends if e["completed"]]

    # ── Completion rate ───────────────────────────────────────────────────────
    completion_rate = (len(completed) / len(read_ends) * 100) if read_ends else 0.0

    # ── Avg session duration ──────────────────────────────────────────────────
    durations = [e["duration_sec"] for e in read_ends if e["duration_sec"]]
    avg_duration = sum(durations) / len(durations) if durations else 0.0

    # ── Peak hour ─────────────────────────────────────────────────────────────
    hour_counter: Counter = Counter()
    late_night = 0
    weekend_count = 0
    weekday_count = 0

    dates_active: set = set()

    for e in events:
        dt = _parse_dt(e["occurred_at"])
        hour_counter[dt.hour] += 1
        dates_active.add(dt.date())

        if dt.hour >= 22 or dt.hour < 5:
            late_night += 1

        if dt.weekday() >= 5:   # Sat=5, Sun=6
            weekend_count += 1
        else:
            weekday_count += 1

    peak_hour: Optional[int] = hour_counter.most_common(1)[0][0] if hour_counter else None

    def _hour_label(h: Optional[int]) -> Optional[str]:
        if h is None:
            return None
        period = "AM" if h < 12 else "PM"
        display = h % 12 or 12
        return f"{display}:00 {period}"

    late_night_pct = (late_night / total * 100) if total else 0.0
    weekend_ratio = (weekend_count / weekday_count) if weekday_count else float(weekend_count)

    # ── Category distribution ─────────────────────────────────────────────────
    cat_counter: Counter = Counter(
        e["category"] for e in events if e["category"]
    )
    top_category = cat_counter.most_common(1)[0][0] if cat_counter else None

    # ── Streak ────────────────────────────────────────────────────────────────
    sorted_dates = sorted(dates_active)
    longest_streak = 1
    current_streak = 1
    for i in range(1, len(sorted_dates)):
        delta = (sorted_dates[i] - sorted_dates[i - 1]).days
        if delta == 1:
            current_streak += 1
            longest_streak = max(longest_streak, current_streak)
        elif delta > 1:
            current_streak = 1

    # ── Avg daily sessions ────────────────────────────────────────────────────
    sessions_per_day: dict = defaultdict(int)
    for e in events:
        dt = _parse_dt(e["occurred_at"])
        sessions_per_day[dt.date()] += 1

    avg_daily = (
        sum(sessions_per_day.values()) / len(sessions_per_day)
        if sessions_per_day else 0.0
    )

    return RuleStats(
        total_events=total,
        total_read_sessions=len(read_ends),
        completion_rate_pct=round(completion_rate, 1),
        avg_session_duration_sec=round(avg_duration, 1),
        peak_hour=peak_hour,
        peak_hour_label=_hour_label(peak_hour),
        top_category=top_category,
        category_distribution=dict(cat_counter),
        longest_streak_days=longest_streak if dates_active else 0,
        active_days=len(dates_active),
        avg_daily_sessions=round(avg_daily, 2),
        late_night_pct=round(late_night_pct, 1),
        weekend_vs_weekday_ratio=round(weekend_ratio, 2),
    )
