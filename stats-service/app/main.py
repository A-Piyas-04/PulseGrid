import os
from typing import List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="stats-service")
Instrumentator().instrument(app).expose(app)

HABIT_SERVICE_URL = os.getenv("HABIT_SERVICE_URL", "http://habit-service:8000")


class Stats(BaseModel):
    total_habits: int
    total_completions: int
    most_completed: Optional[str] = None


def _fetch_habits(user_id: int) -> List[dict]:
    try:
        response = httpx.get(f"{HABIT_SERVICE_URL}/habits/{user_id}", timeout=5.0)
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail=f"habit-service unavailable: {exc}") from exc
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail="Failed to fetch habits")
    return response.json()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/stats/{user_id}", response_model=Stats)
def get_stats(user_id: int):
    habits = _fetch_habits(user_id)
    total_habits = len(habits)
    total_completions = sum(h.get("completions", 0) for h in habits)
    most_completed = None
    if habits:
        top = max(habits, key=lambda h: h.get("completions", 0))
        most_completed = top.get("title")
    return {
        "total_habits": total_habits,
        "total_completions": total_completions,
        "most_completed": most_completed,
    }
