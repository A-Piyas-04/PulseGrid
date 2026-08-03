from typing import Dict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="user-service")
Instrumentator().instrument(app).expose(app)

_users: Dict[int, dict] = {}
_next_id = 1


class UserCreate(BaseModel):
    name: str
    email: str


class User(BaseModel):
    id: int
    name: str
    email: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/users", response_model=User, status_code=201)
def create_user(payload: UserCreate):
    global _next_id
    user = {"id": _next_id, "name": payload.name, "email": payload.email}
    _users[_next_id] = user
    _next_id += 1
    return user


@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int):
    user = _users.get(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user
