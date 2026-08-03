from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app, _habits
import app.main as main


client = TestClient(app)


def setup_function():
    _habits.clear()
    main._next_id = 1


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@patch("app.main._user_exists", return_value=True)
def test_create_list_and_complete_habit(_mock_user):
    create = client.post("/habits", json={"user_id": 1, "title": "Drink water"})
    assert create.status_code == 201
    habit = create.json()
    assert habit["id"] == 1
    assert habit["completions"] == 0
    assert habit["last_completed_at"] is None

    listed = client.get("/habits/1")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    complete = client.post("/habits/1/complete")
    assert complete.status_code == 200
    body = complete.json()
    assert body["completions"] == 1
    assert body["last_completed_at"] is not None


@patch("app.main._user_exists", return_value=False)
def test_create_habit_user_not_found(_mock_user):
    response = client.post("/habits", json={"user_id": 99, "title": "Run"})
    assert response.status_code == 404


def test_complete_habit_not_found():
    response = client.post("/habits/999/complete")
    assert response.status_code == 404
