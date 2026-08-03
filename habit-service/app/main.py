import os
from datetime import datetime, timezone
from typing import Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="habit-service")
Instrumentator().instrument(app).expose(app)

USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8000")

_habits: Dict[int, dict] = {}
_next_id = 1


class HabitCreate(BaseModel):
    user_id: int
    title: str


class Habit(BaseModel):
    id: int
    user_id: int
    title: str
    completions: int
    last_completed_at: Optional[str] = None


def _user_exists(user_id: int) -> bool:
    try:
        response = httpx.get(f"{USER_SERVICE_URL}/users/{user_id}", timeout=5.0)
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail=f"user-service unavailable: {exc}") from exc
    return response.status_code == 200


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/habits", response_model=Habit, status_code=201)
def create_habit(payload: HabitCreate):
    global _next_id
    if not _user_exists(payload.user_id):
        raise HTTPException(status_code=404, detail="User not found")

    habit = {
        "id": _next_id,
        "user_id": payload.user_id,
        "title": payload.title,
        "completions": 0,
        "last_completed_at": None,
    }
    _habits[_next_id] = habit
    _next_id += 1
    return habit


@app.get("/habits/{user_id}", response_model=List[Habit])
def list_habits(user_id: int):
    return [h for h in _habits.values() if h["user_id"] == user_id]


@app.post("/habits/{habit_id}/complete", response_model=Habit)
def complete_habit(habit_id: int):
    habit = _habits.get(habit_id)
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    habit["completions"] += 1
    habit["last_completed_at"] = datetime.now(timezone.utc).isoformat()
    return habit
