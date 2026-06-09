# Activity Insights API

A backend system that ingests a stream of user reading/browsing activity,
extracts behavioural patterns via a rule-based analytics engine, then
synthesises personalised narrative insights using an LLM.

---

## What It Does

Most people have no idea *when* they actually read, what fraction of articles
they finish, or whether they drift between topics over time. This system:

1. **Accepts** a stream of reading/browsing events per user
2. **Analyses** them with deterministic rule-based logic (peak hour, completion
   rate, streaks, late-night ratio, category drift, weekend patterns…)
3. **Narrates** a personalised insight paragraph via Claude, grounded in the
   computed stats — not guesswork

---

## Architecture

```
POST /events  (or /events/batch)
        │
        ▼
   SQLite store
        │
        ▼
GET /insights/{user_id}
        │
        ├─► Rule Engine (analytics.py)
        │       computes ~10 deterministic stats
        │
        └─► LLM (llm.py)
                receives structured stats JSON
                returns 150-200 word narrative
        │
        ▼
   InsightOut (stats + narrative)
```

**Why this split?** The rule engine is the single source of truth for numbers.
The LLM cannot touch raw events — it only sees verified stats. This eliminates
hallucinated figures while letting the LLM do what it's good at: synthesis,
tone, and surfacing non-obvious connections between facts.

---

## Quick Start

### 1. Clone & install

```bash
git clone <your-repo-url>
cd activity-insights
pip install -r requirements.txt
```

### 2. Set your Anthropic API key

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

> **No key?** The system still works — it falls back to a rule-generated
> narrative. Set the key for the full LLM experience.

### 3. Start the server

```bash
uvicorn app.main:app --reload
```

Server is at `http://localhost:8000`. Interactive docs at
`http://localhost:8000/docs`.

### 4. Run the demo seed (generates 60 days of activity + prints insight)

```bash
python seed_demo.py
```

---

## API Reference

### Users

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/users/` | Create a user `{"id": "u1", "name": "Alex"}` |
| `GET`  | `/users/{user_id}` | Get a user |
| `GET`  | `/users/` | List all users |

### Events

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/events/` | Ingest one event |
| `POST` | `/events/batch` | Ingest up to 500 events |
| `GET`  | `/events/{user_id}` | List events for a user |

#### Event schema

```json
{
  "user_id":      "u1",
  "event_type":   "read_end",
  "category":     "tech",
  "title":        "Understanding Transformers",
  "url":          "https://example.com/article",
  "duration_sec": 340,
  "completed":    true,
  "occurred_at":  "2024-06-01T22:15:00+00:00"
}
```

- `event_type`: `read_start` | `read_end` | `browse`
- `category`: `tech` | `science` | `news` | `health` | `finance` |
  `entertainment` | `sports` | `politics` | `education` | `other`
- `occurred_at`: ISO-8601 UTC; defaults to server time if omitted

### Insights

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/insights/{user_id}` | Get insight for user |
| `GET` | `/insights/{user_id}?force_refresh=true` | Bypass cache |

#### Response

```json
{
  "user_id": "u1",
  "user_name": "Alex",
  "stats": {
    "total_events": 120,
    "total_read_sessions": 98,
    "completion_rate_pct": 38.5,
    "avg_session_duration_sec": 214.3,
    "peak_hour": 22,
    "peak_hour_label": "10:00 PM",
    "top_category": "tech",
    "category_distribution": {"tech": 54, "science": 24, "health": 20},
    "longest_streak_days": 12,
    "active_days": 43,
    "avg_daily_sessions": 2.28,
    "late_night_pct": 61.2,
    "weekend_vs_weekday_ratio": 0.82
  },
  "narrative": "Alex, your reading pattern tells a story you probably haven't noticed...",
  "generated_at": "2024-06-10T11:32:00+00:00",
  "from_cache": false
}
```

---

## Running Tests

```bash
pytest tests/ -v
```

8 unit tests cover all analytics rules — no network, no DB required.

---

## Configuration

| Env var | Default | Description |
|---------|---------|-------------|
| `ANTHROPIC_API_KEY` | *(empty)* | Required for LLM narrative; falls back to rule-text if unset |
| `DB_PATH` | `insights.db` | SQLite file path |

---

## What's Missing / What I'd Do Next

| Gap | Why skipped | Next step |
|-----|-------------|-----------|
| Auth (API keys / JWT) | Adds setup friction for reviewer | Add `fastapi-users` or simple API-key middleware |
| Streaming events via Kafka/Redis | Overkill for 24 h | Replace batch endpoint with Kafka consumer |
| Per-user time-zone awareness | Needs user profile | Store `timezone` on user; adjust all hour computations |
| Trend detection (week-over-week) | More data needed | Add windowed stats (last 7d vs prior 7d) |
| Front-end dashboard | Out of scope | React app consuming `/insights` |
| Production DB (Postgres) | SQLite works for demo | Swap `get_conn()` for SQLAlchemy async pool |

---

## Decision Note

See `DECISION.md`.
