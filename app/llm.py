"""
LLM layer – turns rule-based stats into a personalised narrative insight.

Design decision: the LLM receives only structured facts computed by the
analytics engine.  It cannot access raw events.  This keeps the LLM in its
lane (language, synthesis, tone) while rules stay the single source of truth
for numbers.
"""

import os
import json
import httpx
from app.schemas import RuleStats

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = "claude-sonnet-4-20250514"
API_URL = "https://api.anthropic.com/v1/messages"

SYSTEM_PROMPT = """You are a personal data analyst who helps people understand their own habits.
You receive structured statistics about a user's reading and browsing activity and write a
short, warm, non-judgmental insight paragraph (150–200 words).

Rules:
- Highlight 2–3 genuinely surprising or non-obvious patterns.
- Never state obvious facts the user already knows (e.g. "you read articles").
- Be specific: use the actual numbers from the stats.
- End with one actionable, concrete suggestion based on the patterns.
- Do NOT use bullet points – write flowing prose only.
- Do NOT make up any numbers not present in the stats JSON.
"""


def build_user_prompt(user_name: str, stats: RuleStats) -> str:
    stats_json = json.dumps(stats.model_dump(), indent=2)
    return (
        f"User name: {user_name}\n\n"
        f"Activity statistics (computed by rule engine):\n{stats_json}\n\n"
        "Write the personalised insight paragraph."
    )


async def generate_narrative(user_name: str, stats: RuleStats) -> str:
    """Call the Anthropic API and return the narrative string."""
    if not ANTHROPIC_API_KEY:
        return _fallback_narrative(user_name, stats)

    payload = {
        "model": MODEL,
        "max_tokens": 400,
        "system": SYSTEM_PROMPT,
        "messages": [
            {"role": "user", "content": build_user_prompt(user_name, stats)}
        ],
    }

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            API_URL,
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=payload,
        )

    if resp.status_code != 200:
        # Surface a clear error rather than silently falling back
        raise RuntimeError(
            f"Anthropic API error {resp.status_code}: {resp.text[:300]}"
        )

    data = resp.json()
    return data["content"][0]["text"].strip()


def _fallback_narrative(user_name: str, stats: RuleStats) -> str:
    """
    Rule-only fallback used when ANTHROPIC_API_KEY is not set.
    Demonstrates the system still produces value without the LLM.
    """
    lines = [f"Hi {user_name}, here's what your activity data reveals:"]

    if stats.peak_hour_label:
        lines.append(
            f"Your busiest reading hour is {stats.peak_hour_label}, "
            "which suggests that's when your curiosity peaks."
        )
    if stats.completion_rate_pct < 40:
        lines.append(
            f"You start many articles but finish only {stats.completion_rate_pct:.0f}% of them — "
            "you may be scanning for the most relevant content rather than reading linearly."
        )
    if stats.late_night_pct > 20:
        lines.append(
            f"{stats.late_night_pct:.0f}% of your reading happens late at night, "
            "which could be affecting your sleep quality."
        )
    if stats.top_category:
        lines.append(f"Your dominant interest is {stats.top_category}.")
    if stats.longest_streak_days >= 3:
        lines.append(
            f"Your longest reading streak was {stats.longest_streak_days} consecutive days — "
            "a sign of consistent intellectual engagement."
        )

    lines.append(
        "(Note: set ANTHROPIC_API_KEY for a richer, LLM-generated narrative.)"
    )
    return " ".join(lines)
