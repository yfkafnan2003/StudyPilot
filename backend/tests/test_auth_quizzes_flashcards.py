from app.api.dependencies import get_current_user
from app.models import User


def create_subject(client, name="Test Subject"):
    response = client.post(
        "/api/subjects/",
        json={"name": name, "description": "Test description"},
    )
    assert response.status_code == 201
    return response.json()


def test_user_registration_and_login(client):
    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "New User",
            "email": "newuser@example.com",
            "password": "securepassword123",
        },
    )

    assert registration.status_code == 201
    assert registration.json()["email"] == "newuser@example.com"
    assert "hashed_password" not in registration.json()

    login = client.post(
        "/api/auth/login",
        json={
            "email": "newuser@example.com",
            "password": "securepassword123",
        },
    )

    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"
    assert login.json()["access_token"]


def test_registration_rejects_duplicate_email(client):
    payload = {
        "full_name": "Duplicate User",
        "email": "duplicate@example.com",
        "password": "securepassword123",
    }

    assert client.post("/api/auth/register", json=payload).status_code == 201
    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 400


def test_login_rejects_invalid_credentials(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "missing@example.com",
            "password": "wrongpassword",
        },
    )

    assert response.status_code == 401


def test_get_current_user_profile(authenticated_client):
    response = authenticated_client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"
    assert "hashed_password" not in response.json()


def test_quiz_and_question_crud(authenticated_client):
    subject = create_subject(authenticated_client)

    quiz_response = authenticated_client.post(
        f"/api/subjects/{subject['id']}/quizzes",
        json={
            "title": "Python Basics",
            "subject_id": subject["id"],
            "total_questions": 1,
        },
    )

    assert quiz_response.status_code == 201
    quiz = quiz_response.json()
    assert quiz["title"] == "Python Basics"

    quiz_list = authenticated_client.get(
        f"/api/subjects/{subject['id']}/quizzes"
    )
    assert quiz_list.status_code == 200
    assert len(quiz_list.json()) == 1

    quiz_detail = authenticated_client.get(
        f"/api/quizzes/{quiz['id']}"
    )
    assert quiz_detail.status_code == 200

    question_response = authenticated_client.post(
        f"/api/quizzes/{quiz['id']}/questions",
        json={
            "question_text": "What is Python?",
            "option_a": "A programming language",
            "option_b": "A database",
            "option_c": "An operating system",
            "option_d": "A web browser",
            "correct_answer": "A",
            "explanation": "Python is a programming language.",
            "quiz_id": quiz["id"],
        },
    )

    assert question_response.status_code == 201
    question = question_response.json()
    assert question["correct_answer"] == "A"

    questions = authenticated_client.get(
        f"/api/quizzes/{quiz['id']}/questions"
    )
    assert questions.status_code == 200
    assert len(questions.json()) == 1

    delete_question = authenticated_client.delete(
        f"/api/questions/{question['id']}"
    )
    assert delete_question.status_code == 204

    questions = authenticated_client.get(
        f"/api/quizzes/{quiz['id']}/questions"
    )
    assert questions.json() == []

    delete_quiz = authenticated_client.delete(
        f"/api/quizzes/{quiz['id']}"
    )
    assert delete_quiz.status_code == 204

    missing_quiz = authenticated_client.get(
        f"/api/quizzes/{quiz['id']}"
    )
    assert missing_quiz.status_code == 404


def test_quiz_rejects_access_from_another_user(
    authenticated_client,
    db_session,
):
    subject = create_subject(authenticated_client)

    quiz_response = authenticated_client.post(
        f"/api/subjects/{subject['id']}/quizzes",
        json={
            "title": "Private Quiz",
            "subject_id": subject["id"],
            "total_questions": 1,
        },
    )
    assert quiz_response.status_code == 201
    quiz_id = quiz_response.json()["id"]

    other_user = User(
        full_name="Other User",
        email="other-quiz@example.com",
        hashed_password="test-password-hash",
        is_active=True,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: other_user
    )

    response = authenticated_client.get(f"/api/quizzes/{quiz_id}")
    assert response.status_code == 404


def test_flashcard_crud(authenticated_client):
    subject = create_subject(authenticated_client)

    create_response = authenticated_client.post(
        "/api/flashcards/",
        json={
            "front": "What is Python?",
            "back": "A programming language.",
            "subject_id": subject["id"],
        },
    )

    assert create_response.status_code == 201
    flashcard = create_response.json()
    assert flashcard["front"] == "What is Python?"

    list_response = authenticated_client.get("/api/flashcards/")
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    filtered_response = authenticated_client.get(
        f"/api/flashcards/?subject_id={subject['id']}"
    )
    assert len(filtered_response.json()) == 1

    detail_response = authenticated_client.get(
        f"/api/flashcards/{flashcard['id']}"
    )
    assert detail_response.status_code == 200
    assert detail_response.json()["back"] == "A programming language."

    delete_response = authenticated_client.delete(
        f"/api/flashcards/{flashcard['id']}"
    )
    assert delete_response.status_code == 204

    missing_response = authenticated_client.get(
        f"/api/flashcards/{flashcard['id']}"
    )
    assert missing_response.status_code == 404


def test_flashcard_rejects_access_from_another_user(
    authenticated_client,
    db_session,
):
    subject = create_subject(authenticated_client)

    flashcard_response = authenticated_client.post(
        "/api/flashcards/",
        json={
            "front": "Private question",
            "back": "Private answer",
            "subject_id": subject["id"],
        },
    )
    assert flashcard_response.status_code == 201
    flashcard_id = flashcard_response.json()["id"]

    other_user = User(
        full_name="Other User",
        email="other-flashcard@example.com",
        hashed_password="test-password-hash",
        is_active=True,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: other_user
    )

    response = authenticated_client.get(
        f"/api/flashcards/{flashcard_id}"
    )
    assert response.status_code == 404
