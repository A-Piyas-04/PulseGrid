from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@patch(
    "app.main._fetch_habits",
    return_value=[
        {"id": 1, "user_id": 1, "title": "Drink water", "completions": 3},
        {"id": 2, "user_id": 1, "title": "Read", "completions": 5},
    ],
)
def test_get_stats(_mock_fetch):
    response = client.get("/stats/1")
    assert response.status_code == 200
    assert response.json() == {
        "total_habits": 2,
        "total_completions": 8,
        "most_completed": "Read",
    }


@patch("app.main._fetch_habits", return_value=[])
def test_get_stats_empty(_mock_fetch):
    response = client.get("/stats/1")
    assert response.status_code == 200
    assert response.json() == {
        "total_habits": 0,
        "total_completions": 0,
        "most_completed": None,
    }
