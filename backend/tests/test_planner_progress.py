from datetime import date

from app.api.dependencies import get_current_user
from app.main import app
from app.models import User


def test_planner_crud(authenticated_client):
    client = authenticated_client

    response = client.post("/api/planner/", json={
        "title": "Study Python",
        "description": "Practice FastAPI",
        "due_date": "2026-12-10T10:00:00",
    })
    assert response.status_code == 201
    task_id = response.json()["id"]

    response = client.get("/api/planner/")
    assert response.status_code == 200
    assert len(response.json()) == 1

    response = client.get(f"/api/planner/{task_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Study Python"

    response = client.patch(f"/api/planner/{task_id}", json={
        "title": "Study Advanced Python",
        "is_completed": True,
    })
    assert response.status_code == 200
    assert response.json()["title"] == "Study Advanced Python"
    assert response.json()["is_completed"] is True

    response = client.delete(f"/api/planner/{task_id}")
    assert response.status_code == 204

    response = client.get(f"/api/planner/{task_id}")
    assert response.status_code == 404


def test_progress_crud(authenticated_client):
    client = authenticated_client

    response = client.post("/api/progress/", json={
        "study_date": str(date.today()),
        "study_minutes": 90,
        "quizzes_completed": 2,
        "flashcards_reviewed": 15,
    })
    assert response.status_code == 201
    progress_id = response.json()["id"]

    response = client.get("/api/progress/")
    assert response.status_code == 200
    assert len(response.json()) == 1

    response = client.get(f"/api/progress/{progress_id}")
    assert response.status_code == 200
    assert response.json()["study_minutes"] == 90

    response = client.delete(f"/api/progress/{progress_id}")
    assert response.status_code == 204

    response = client.get(f"/api/progress/{progress_id}")
    assert response.status_code == 404


def test_progress_rejects_negative_values(authenticated_client):
    response = authenticated_client.post("/api/progress/", json={
        "study_date": str(date.today()),
        "study_minutes": -10,
    })

    assert response.status_code == 422


def test_planner_rejects_access_to_another_users_task(client, db_session):
    first_user = User(
        full_name="First User",
        email="first@example.com",
        hashed_password="test-hash",
        is_active=True,
    )
    second_user = User(
        full_name="Second User",
        email="second@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    db_session.add_all([first_user, second_user])
    db_session.commit()
    db_session.refresh(first_user)
    db_session.refresh(second_user)

    app.dependency_overrides[get_current_user] = lambda: first_user

    response = client.post("/api/planner/", json={
        "title": "Private task",
    })
    assert response.status_code == 201
    task_id = response.json()["id"]

    app.dependency_overrides[get_current_user] = lambda: second_user

    response = client.get(f"/api/planner/{task_id}")
    assert response.status_code == 404

    response = client.patch(f"/api/planner/{task_id}", json={
        "title": "Unauthorized edit",
    })
    assert response.status_code == 404

    response = client.delete(f"/api/planner/{task_id}")
    assert response.status_code == 404


def test_progress_rejects_access_to_another_users_entry(client, db_session):
    first_user = User(
        full_name="First User",
        email="first@example.com",
        hashed_password="test-hash",
        is_active=True,
    )
    second_user = User(
        full_name="Second User",
        email="second@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    db_session.add_all([first_user, second_user])
    db_session.commit()
    db_session.refresh(first_user)
    db_session.refresh(second_user)

    app.dependency_overrides[get_current_user] = lambda: first_user

    response = client.post("/api/progress/", json={
        "study_date": str(date.today()),
        "study_minutes": 60,
    })
    assert response.status_code == 201
    progress_id = response.json()["id"]

    app.dependency_overrides[get_current_user] = lambda: second_user

    response = client.get(f"/api/progress/{progress_id}")
    assert response.status_code == 404

    response = client.delete(f"/api/progress/{progress_id}")
    assert response.status_code == 404
