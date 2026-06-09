#!/usr/bin/env python3
"""
seed_demo.py
────────────
Creates a demo user, sends 60 days of realistic reading activity,
then prints the generated insight.

Usage:
    python seed_demo.py [--base-url http://localhost:8000]
"""

import argparse
import json
import random
import sys
from datetime import datetime, timedelta, timezone

import httpx

# ── realistic content corpus ──────────────────────────────────────────────────
ARTICLES = [
    ("tech",          "Why Python is Still the Top Language in 2025"),
    ("tech",          "Understanding Transformer Architecture"),
    ("tech",          "Docker vs Kubernetes: When to Use Which"),
    ("tech",          "The Hidden Cost of Microservices"),
    ("science",       "New Evidence for Water on Mars"),
    ("science",       "CRISPR Gene Editing Reaches Human Trials"),
    ("science",       "Why Sleep is the Brain's Cleaning Cycle"),
    ("health",        "The Surprising Link Between Gut and Mood"),
    ("health",        "Running 5km a Day: What Really Happens"),
    ("finance",       "Index Funds vs Active Management"),
    ("finance",       "How Inflation Erodes Savings Silently"),
    ("education",     "The Feynman Technique for Faster Learning"),
    ("education",     "Why Spaced Repetition Beats Cramming"),
    ("news",          "Global Supply Chain Update"),
    ("entertainment", "Why Slow TV is Catching On"),
]


def random_iso(base: datetime, hour_bias: list[int]) -> str:
    """Return ISO-8601 timestamp biased toward certain hours."""
    hour = random.choices(
        hour_bias + [random.randint(0, 23)],
        weights=[3] * len(hour_bias) + [1],
    )[0] % 24
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return base.replace(hour=hour, minute=minute, second=second).isoformat()


def build_events(user_id: str) -> list[dict]:
    """Generate ~60 days of reading events with realistic patterns."""
    events = []
    now = datetime.now(timezone.utc)
    # User tends to read late evening (21-23) and early morning (7-9)
    hour_bias = [21, 22, 23, 7, 8]

    for day_offset in range(60):
        day = now - timedelta(days=60 - day_offset)
        # Skip some days (nobody reads every single day)
        if random.random() < 0.25:
            continue

        n_sessions = random.randint(1, 5)
        for _ in range(n_sessions):
            category, title = random.choice(ARTICLES)
            start_ts = random_iso(day, hour_bias)
            duration = random.randint(45, 900)
            # Completion: longer articles less likely to be finished
            completed = random.random() < (0.7 if duration < 200 else 0.35)

            events.append({
                "user_id": user_id,
                "event_type": "read_start",
                "category": category,
                "title": title,
                "occurred_at": start_ts,
            })
            events.append({
                "user_id": user_id,
                "event_type": "read_end",
                "category": category,
                "title": title,
                "duration_sec": duration,
                "completed": completed,
                "occurred_at": start_ts,
            })

    return events


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    user_id = "demo_user_01"
    user_name = "Alex"

    with httpx.Client(base_url=base, timeout=30) as client:
        # ── 1. Create user ──────────────────────────────────────────────────
        print(f"Creating user '{user_id}'…")
        r = client.post("/users/", json={"id": user_id, "name": user_name})
        if r.status_code == 409:
            print("  (user already exists, continuing)")
        elif r.status_code != 201:
            print(f"  ERROR: {r.status_code} {r.text}")
            sys.exit(1)

        # ── 2. Send events in batches ───────────────────────────────────────
        events = build_events(user_id)
        print(f"Sending {len(events)} events in batches…")
        batch_size = 100
        for i in range(0, len(events), batch_size):
            batch = events[i: i + batch_size]
            r = client.post("/events/batch", json={"events": batch})
            if r.status_code != 201:
                print(f"  Batch error: {r.status_code} {r.text}")
                sys.exit(1)
            print(f"  Batch {i // batch_size + 1}: inserted {r.json()['inserted']}")

        # ── 3. Fetch insight ────────────────────────────────────────────────
        print("\nGenerating insight (this calls the LLM)…\n")
        r = client.get(f"/insights/{user_id}?force_refresh=true", timeout=60)
        if r.status_code != 200:
            print(f"ERROR: {r.status_code} {r.text}")
            sys.exit(1)

        insight = r.json()
        stats = insight["stats"]

        print("=" * 60)
        print(f"INSIGHTS FOR {insight['user_name'].upper()}")
        print("=" * 60)
        print(f"\n📊 Key Stats")
        print(f"   Total events      : {stats['total_events']}")
        print(f"   Active days       : {stats['active_days']}")
        print(f"   Completion rate   : {stats['completion_rate_pct']}%")
        print(f"   Peak hour         : {stats['peak_hour_label']}")
        print(f"   Top category      : {stats['top_category']}")
        print(f"   Longest streak    : {stats['longest_streak_days']} days")
        print(f"   Late-night reads  : {stats['late_night_pct']}%")
        print(f"\n💡 Narrative\n")
        print(insight["narrative"])
        print("\n" + "=" * 60)
        print(f"Generated at: {insight['generated_at']}")


if __name__ == "__main__":
    main()
