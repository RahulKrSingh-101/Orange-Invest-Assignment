"""
tests/test_analytics.py
Tests for the rule-based analytics engine (no network, no DB).
"""

import pytest
from datetime import datetime, timedelta, timezone
from app.analytics import compute_stats


def make_event(event_type="read_end", category="tech", duration=300,
               completed=True, hour=22, day_offset=0):
    base = datetime(2024, 6, 1, tzinfo=timezone.utc) + timedelta(days=day_offset)
    ts = base.replace(hour=hour).isoformat()
    return {
        "event_type": event_type,
        "category": category,
        "duration_sec": duration,
        "completed": int(completed),
        "occurred_at": ts,
    }


def test_empty_events_returns_zero_stats():
    stats = compute_stats([])
    assert stats.total_events == 0
    assert stats.completion_rate_pct == 0.0
    assert stats.peak_hour is None


def test_completion_rate():
    events = (
        [make_event(completed=True)] * 3 +
        [make_event(completed=False)] * 7
    )
    stats = compute_stats(events)
    assert stats.completion_rate_pct == 30.0


def test_peak_hour():
    events = (
        [make_event(hour=22)] * 5 +
        [make_event(hour=9)] * 2
    )
    stats = compute_stats(events)
    assert stats.peak_hour == 22
    assert stats.peak_hour_label == "10:00 PM"


def test_top_category():
    events = (
        [make_event(category="tech")] * 4 +
        [make_event(category="science")] * 2 +
        [make_event(category="health")] * 1
    )
    stats = compute_stats(events)
    assert stats.top_category == "tech"


def test_late_night_pct():
    events = (
        [make_event(hour=23)] * 4 +   # late night
        [make_event(hour=10)] * 6     # daytime
    )
    stats = compute_stats(events)
    assert stats.late_night_pct == 40.0


def test_streak():
    # 3 consecutive days + gap + 1 day → longest streak = 3
    events = (
        [make_event(day_offset=0)] +
        [make_event(day_offset=1)] +
        [make_event(day_offset=2)] +
        [make_event(day_offset=5)]   # gap
    )
    stats = compute_stats(events)
    assert stats.longest_streak_days == 3
    assert stats.active_days == 4


def test_avg_duration():
    events = [
        make_event(duration=100),
        make_event(duration=200),
        make_event(duration=300),
    ]
    stats = compute_stats(events)
    assert stats.avg_session_duration_sec == 200.0


def test_weekend_ratio():
    # 2024-06-01 is Saturday → offset 0,1 = weekend; offset 2,3,4 = Mon-Wed
    events = (
        [make_event(day_offset=0)] * 2 +   # weekend
        [make_event(day_offset=2)] * 4      # weekday
    )
    stats = compute_stats(events)
    assert stats.weekend_vs_weekday_ratio == pytest.approx(0.5, 0.01)
