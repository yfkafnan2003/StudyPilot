from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_api_routes_require_authentication():
    protected_routes = [
        ("/api/auth/me", "get"),
        ("/api/subjects/", "get"),
        ("/api/documents/", "get"),
        ("/api/flashcards/", "get"),
        ("/api/planner/", "get"),
        ("/api/progress/", "get"),
    ]

    for path, method in protected_routes:
        response = getattr(client, method)(path)
        assert response.status_code in (401, 403), (
            f"{path} returned {response.status_code}"
        )


def test_openapi_available():
    response = client.get("/openapi.json")
    assert response.status_code == 200

    paths = response.json()["paths"]

    expected_routes = [
        "/api/auth/register",
        "/api/auth/login",
        "/api/subjects/",
        "/api/documents/",
        "/api/flashcards/",
        "/api/planner/",
        "/api/progress/",
        "/api/quizzes/{quiz_id}",
    ]

    for route in expected_routes:
        assert route in paths, f"Missing route: {route}"
