from fastapi.testclient import TestClient

from app.main import app, _users


client = TestClient(app)


def setup_function():
    _users.clear()
    import app.main as main

    main._next_id = 1


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_get_user():
    create = client.post("/users", json={"name": "Ada", "email": "ada@example.com"})
    assert create.status_code == 201
    body = create.json()
    assert body["id"] == 1
    assert body["name"] == "Ada"
    assert body["email"] == "ada@example.com"

    get = client.get("/users/1")
    assert get.status_code == 200
    assert get.json() == body


def test_get_user_not_found():
    response = client.get("/users/999")
    assert response.status_code == 404
