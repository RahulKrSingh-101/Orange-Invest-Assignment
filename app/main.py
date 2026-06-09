"""
Activity Insights API
Accepts a stream of user reading/browsing activity, runs rule-based analysis,
then synthesises personalised insights via an LLM.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import init_db
from app.routes import events, insights, users

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Activity Insights API",
    description="Stream user activity → find patterns → surface personalised insights",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router,   prefix="/users",   tags=["users"])
app.include_router(events.router,  prefix="/events",  tags=["events"])
app.include_router(insights.router, prefix="/insights", tags=["insights"])

@app.get("/", tags=["health"])
def root():
    return {"status": "ok", "message": "Activity Insights API is running"}

@app.get("/health", tags=["health"])
def health():
    return {"status": "healthy"}
