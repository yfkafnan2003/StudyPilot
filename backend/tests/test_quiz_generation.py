import json

import app.api.quizzes as quizzes_api
from app.models import Document, Quiz, Question

from tests.conftest import *


def create_document(client, db_session, extracted_text="Python is a programming language."):
    subject_response = client.post(
        "/api/subjects/",
        json={"name": "Python", "description": "Python studies"},
    )
    assert subject_response.status_code == 201

    subject_id = subject_response.json()["id"]

    document = Document(
        title="Python Notes",
        file_name="python.pdf",
        file_path="uploads/python.pdf",
        file_type="application/pdf",
        file_size=100,
        extracted_text=extracted_text,
        subject_id=subject_id,
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    return document


def sample_questions():
    return [
        {
            "question_text": "What is Python?",
            "option_a": "A programming language",
            "option_b": "A database",
            "option_c": "An operating system",
            "option_d": "A web browser",
            "correct_answer": "A",
            "explanation": "Python is a programming language.",
        },
        {
            "question_text": "Which type of language is Python?",
            "option_a": "Machine language",
            "option_b": "High-level language",
            "option_c": "Assembly language",
            "option_d": "Markup language",
            "correct_answer": "B",
            "explanation": "Python is a high-level programming language.",
        },
    ]


def test_generate_quiz_from_document(authenticated_client, db_session, monkeypatch):
    document = create_document(authenticated_client, db_session)

    async def mock_generate_text(prompt):
        assert "Python is a programming language." in prompt
        assert "exactly 2" in prompt
        return json.dumps(sample_questions())

    monkeypatch.setattr(quizzes_api, "generate_text", mock_generate_text)

    response = authenticated_client.post(
        f"/api/documents/{document.id}/generate-quiz",
        json={"question_count": 2},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["quiz"]["title"] == "Python Notes - AI Quiz"
    assert data["quiz"]["total_questions"] == 2
    assert len(data["questions"]) == 2
    assert data["questions"][0]["correct_answer"] == "A"

    assert db_session.query(Quiz).count() == 1
    assert db_session.query(Question).count() == 2


def test_generate_quiz_rejects_missing_document(authenticated_client):
    response = authenticated_client.post(
        "/api/documents/9999/generate-quiz",
        json={"question_count": 2},
    )

    assert response.status_code == 404


def test_generate_quiz_rejects_empty_document(
    authenticated_client,
    db_session,
):
    document = create_document(
        authenticated_client,
        db_session,
        extracted_text="   ",
    )

    response = authenticated_client.post(
        f"/api/documents/{document.id}/generate-quiz",
        json={"question_count": 2},
    )

    assert response.status_code == 422


def test_generate_quiz_rejects_invalid_ai_json(
    authenticated_client,
    db_session,
    monkeypatch,
):
    document = create_document(authenticated_client, db_session)

    async def mock_generate_text(prompt):
        return "This is not JSON"

    monkeypatch.setattr(quizzes_api, "generate_text", mock_generate_text)

    response = authenticated_client.post(
        f"/api/documents/{document.id}/generate-quiz",
        json={"question_count": 2},
    )

    assert response.status_code == 502
    assert db_session.query(Quiz).count() == 0


def test_generate_quiz_rejects_wrong_question_count(
    authenticated_client,
    db_session,
    monkeypatch,
):
    document = create_document(authenticated_client, db_session)

    async def mock_generate_text(prompt):
        return json.dumps(sample_questions()[:1])

    monkeypatch.setattr(quizzes_api, "generate_text", mock_generate_text)

    response = authenticated_client.post(
        f"/api/documents/{document.id}/generate-quiz",
        json={"question_count": 2},
    )

    assert response.status_code == 502
    assert db_session.query(Quiz).count() == 0


def test_generate_quiz_rejects_invalid_question_count(authenticated_client):
    response = authenticated_client.post(
        "/api/documents/1/generate-quiz",
        json={"question_count": 0},
    )

    assert response.status_code == 422
