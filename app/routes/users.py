from fastapi import APIRouter, HTTPException
from app.database import get_conn
from app.schemas import UserCreate, UserOut

router = APIRouter()


@router.post("/", response_model=UserOut, status_code=201)
def create_user(body: UserCreate):
    conn = get_conn()
    try:
        existing = conn.execute(
            "SELECT * FROM users WHERE id = ?", (body.id,)
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="User ID already exists")
        conn.execute(
            "INSERT INTO users (id, name) VALUES (?, ?)", (body.id, body.name)
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (body.id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: str):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="User not found")
        return dict(row)
    finally:
        conn.close()


@router.get("/", response_model=list[UserOut])
def list_users():
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
