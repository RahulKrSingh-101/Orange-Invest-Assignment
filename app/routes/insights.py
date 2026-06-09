"""
Insights route.

Flow:
  1. Load all events for user from DB
  2. Run rule-based analytics engine  → RuleStats
  3. Send stats to LLM               → narrative string
  4. Cache result (invalidated on new events)
  5. Return combined InsightOut
"""

import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query
from app.database import get_conn
from app.schemas import InsightOut, RuleStats
from app.analytics import compute_stats
from app.llm import generate_narrative

router = APIRouter()


@router.get("/{user_id}", response_model=InsightOut)
async def get_insight(
    user_id: str,
    force_refresh: bool = Query(False, description="Bypass cache and recompute"),
):
    conn = get_conn()
    try:
        # Verify user exists
        user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user_row:
            raise HTTPException(status_code=404, detail="User not found")
        user = dict(user_row)

        # Check cache
        if not force_refresh:
            cached = conn.execute(
                "SELECT payload FROM insight_cache WHERE user_id = ?", (user_id,)
            ).fetchone()
            if cached:
                payload = json.loads(cached["payload"])
                payload["from_cache"] = True
                return payload

        # Load events
        rows = conn.execute(
            "SELECT * FROM events WHERE user_id = ? ORDER BY occurred_at ASC",
            (user_id,),
        ).fetchall()
        events = [dict(r) for r in rows]

        if len(events) < 3:
            raise HTTPException(
                status_code=422,
                detail="Not enough activity data yet. Send at least 3 events first.",
            )

        # Rule-based layer
        stats: RuleStats = compute_stats(events)

        # LLM layer
        narrative = await generate_narrative(user["name"], stats)

        generated_at = datetime.now(timezone.utc).isoformat()

        result = InsightOut(
            user_id=user_id,
            user_name=user["name"],
            stats=stats,
            narrative=narrative,
            generated_at=generated_at,
            from_cache=False,
        )

        # Cache
        conn.execute(
            """
            INSERT INTO insight_cache (user_id, payload, generated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET payload=excluded.payload, generated_at=excluded.generated_at
            """,
            (user_id, result.model_dump_json(), generated_at),
        )
        conn.commit()
        return result

    finally:
        conn.close()
