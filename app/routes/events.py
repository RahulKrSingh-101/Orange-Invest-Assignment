from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from app.database import get_conn
from app.schemas import EventIn, EventOut, BatchEventsIn

router = APIRouter()


def _insert_event(conn, e: EventIn) -> int:
    occurred_at = e.occurred_at or datetime.now(timezone.utc).isoformat()
    cursor = conn.execute(
        """
        INSERT INTO events
            (user_id, event_type, category, title, url, duration_sec, completed, occurred_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            e.user_id, e.event_type, e.category, e.title,
            e.url, e.duration_sec, int(e.completed), occurred_at,
        ),
    )
    return cursor.lastrowid


def _user_exists(conn, user_id: str) -> bool:
    row = conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone()
    return row is not None


# ── Single event ──────────────────────────────────────────────────────────────

@router.post("/", response_model=EventOut, status_code=201)
def ingest_event(body: EventIn):
    conn = get_conn()
    try:
        if not _user_exists(conn, body.user_id):
            raise HTTPException(status_code=404, detail="User not found. Create the user first.")
        event_id = _insert_event(conn, body)
        # Invalidate insight cache for this user
        conn.execute("DELETE FROM insight_cache WHERE user_id = ?", (body.user_id,))
        conn.commit()
        row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        r = dict(row)
        r["completed"] = bool(r["completed"])
        return r
    finally:
        conn.close()


# ── Batch events ──────────────────────────────────────────────────────────────

@router.post("/batch", status_code=201)
def ingest_batch(body: BatchEventsIn):
    conn = get_conn()
    try:
        user_ids = {e.user_id for e in body.events}
        for uid in user_ids:
            if not _user_exists(conn, uid):
                raise HTTPException(
                    status_code=404,
                    detail=f"User '{uid}' not found. Create the user first.",
                )
        inserted_ids = [_insert_event(conn, e) for e in body.events]
        for uid in user_ids:
            conn.execute("DELETE FROM insight_cache WHERE user_id = ?", (uid,))
        conn.commit()
        return {"inserted": len(inserted_ids), "ids": inserted_ids}
    finally:
        conn.close()


# ── List events for a user ────────────────────────────────────────────────────

@router.get("/{user_id}", response_model=list[EventOut])
def list_events(user_id: str, limit: int = 200):
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM events WHERE user_id = ? ORDER BY occurred_at DESC LIMIT ?",
            (user_id, min(limit, 1000)),
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["completed"] = bool(d["completed"])
            result.append(d)
        return result
    finally:
        conn.close()
