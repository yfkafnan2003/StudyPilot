from io import BytesIO
from pathlib import Path

import pymupdf as fitz

from app.api.dependencies import get_current_user
from app.main import app
from app.models import User


def test_subject_crud(authenticated_client):
    client = authenticated_client

    response = client.post("/api/subjects/", json={
        "name": "Python",
        "description": "Backend development",
        "color": "#123456",
    })
    assert response.status_code == 201
    subject_id = response.json()["id"]

    response = client.get("/api/subjects/")
    assert response.status_code == 200
    assert len(response.json()) == 1

    response = client.get(f"/api/subjects/{subject_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Python"

    response = client.patch(f"/api/subjects/{subject_id}", json={
        "name": "Advanced Python",
    })
    assert response.status_code == 200
    assert response.json()["name"] == "Advanced Python"

    response = client.delete(f"/api/subjects/{subject_id}")
    assert response.status_code == 204

    response = client.get(f"/api/subjects/{subject_id}")
    assert response.status_code == 404


def test_subject_ownership(client, db_session):
    first_user = User(
        full_name="First User",
        email="subject-first@example.com",
        hashed_password="test-hash",
        is_active=True,
    )
    second_user = User(
        full_name="Second User",
        email="subject-second@example.com",
        hashed_password="test-hash",
        is_active=True,
    )
    db_session.add_all([first_user, second_user])
    db_session.commit()
    db_session.refresh(first_user)
    db_session.refresh(second_user)

    app.dependency_overrides[get_current_user] = lambda: first_user
    response = client.post("/api/subjects/", json={"name": "Private Subject"})
    assert response.status_code == 201
    subject_id = response.json()["id"]

    app.dependency_overrides[get_current_user] = lambda: second_user

    assert client.get(f"/api/subjects/{subject_id}").status_code == 404
    assert client.patch(
        f"/api/subjects/{subject_id}",
        json={"name": "Unauthorized"},
    ).status_code == 404
    assert client.delete(f"/api/subjects/{subject_id}").status_code == 404


def test_document_crud(authenticated_client):
    client = authenticated_client

    subject_response = client.post("/api/subjects/", json={
        "name": "Document Subject",
    })
    assert subject_response.status_code == 201
    subject_id = subject_response.json()["id"]

    response = client.post("/api/documents/", json={
        "title": "Lecture Notes",
        "file_name": "lecture.pdf",
        "file_path": "uploads/lecture.pdf",
        "file_type": "application/pdf",
        "file_size": 100,
        "subject_id": subject_id,
    })
    assert response.status_code == 201
    document_id = response.json()["id"]

    response = client.get("/api/documents/")
    assert response.status_code == 200
    assert len(response.json()) == 1

    response = client.get(f"/api/documents/{document_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Lecture Notes"

    response = client.delete(f"/api/documents/{document_id}")
    assert response.status_code == 204

    assert client.get(f"/api/documents/{document_id}").status_code == 404


def test_document_requires_owned_subject(authenticated_client):
    response = authenticated_client.post("/api/documents/", json={
        "title": "Invalid Document",
        "file_name": "notes.pdf",
        "file_path": "uploads/notes.pdf",
        "subject_id": 9999,
    })
    assert response.status_code == 404


def test_pdf_upload_and_text_extraction(authenticated_client, monkeypatch, tmp_path):
    import app.api.documents as documents_api

    monkeypatch.setattr(documents_api, "UPLOAD_DIR", tmp_path)

    subject_response = authenticated_client.post("/api/subjects/", json={
        "name": "PDF Subject",
    })
    subject_id = subject_response.json()["id"]

    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "StudyPilot PDF extraction test")
    pdf_bytes = pdf.tobytes()
    pdf.close()

    response = authenticated_client.post(
        "/api/documents/upload",
        data={"subject_id": str(subject_id), "title": "Test PDF"},
        files={"file": ("test.pdf", pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 201
    document_id = response.json()["id"]

    from app.models import Document

    document = authenticated_client.get(
        f"/api/documents/{document_id}"
    )
    assert document.status_code == 200
    assert document.json()["title"] == "Test PDF"

    stored_file = Path(document.json()["file_path"])
    assert stored_file.exists()
    assert "StudyPilot PDF extraction test" in (
        document.json().get("extracted_text", "")
    )


def test_pdf_upload_rejects_invalid_file(authenticated_client):
    subject_response = authenticated_client.post("/api/subjects/", json={
        "name": "Validation Subject",
    })
    subject_id = subject_response.json()["id"]

    response = authenticated_client.post(
        "/api/documents/upload",
        data={"subject_id": str(subject_id)},
        files={"file": ("fake.pdf", b"not a real PDF", "application/pdf")},
    )

    assert response.status_code == 400

def test_document_summarization(authenticated_client, db_session, monkeypatch):
    import app.api.documents as documents_api
    from app.models import Document

    subject_response = authenticated_client.post(
        "/api/subjects/",
        json={"name": "Summary Subject"},
    )
    subject_id = subject_response.json()["id"]

    document_response = authenticated_client.post(
        "/api/documents/",
        json={
            "title": "Python Notes",
            "file_name": "python.pdf",
            "file_path": "uploads/python.pdf",
            "subject_id": subject_id,
        },
    )
    document_id = document_response.json()["id"]

    document = db_session.query(Document).filter(
        Document.id == document_id
    ).first()
    document.extracted_text = "Python is a programming language."
    db_session.commit()

    async def mock_generate_text(prompt):
        assert "Python is a programming language." in prompt
        return "Python is a versatile programming language."

    monkeypatch.setattr(
        documents_api,
        "generate_text",
        mock_generate_text,
    )

    response = authenticated_client.post(
        f"/api/documents/{document_id}/summarize"
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == document_id
    assert response.json()["title"] == "Python Notes"
    assert response.json()["summary"] == (
        "Python is a versatile programming language."
    )


def test_document_summarization_rejects_empty_text(authenticated_client):
    subject_response = authenticated_client.post(
        "/api/subjects/",
        json={"name": "Empty Summary Subject"},
    )
    subject_id = subject_response.json()["id"]

    document_response = authenticated_client.post(
        "/api/documents/",
        json={
            "title": "Empty Notes",
            "file_name": "empty.pdf",
            "file_path": "uploads/empty.pdf",
            "subject_id": subject_id,
        },
    )
    document_id = document_response.json()["id"]

    response = authenticated_client.post(
        f"/api/documents/{document_id}/summarize"
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "This document has no extractable text to summarize"
    )


def test_document_summarization_handles_gemini_error(
    authenticated_client,
    db_session,
    monkeypatch,
):
    import app.api.documents as documents_api
    from app.models import Document

    subject_response = authenticated_client.post(
        "/api/subjects/",
        json={"name": "AI Error Subject"},
    )
    subject_id = subject_response.json()["id"]

    document_response = authenticated_client.post(
        "/api/documents/",
        json={
            "title": "AI Error Notes",
            "file_name": "error.pdf",
            "file_path": "uploads/error.pdf",
            "subject_id": subject_id,
        },
    )
    document_id = document_response.json()["id"]

    document = db_session.query(Document).filter(
        Document.id == document_id
    ).first()
    document.extracted_text = "Some study content."
    db_session.commit()

    async def mock_generate_text(prompt):
        raise RuntimeError("Gemini unavailable")

    monkeypatch.setattr(
        documents_api,
        "generate_text",
        mock_generate_text,
    )

    response = authenticated_client.post(
        f"/api/documents/{document_id}/summarize"
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI summarization service is currently unavailable"
    )

def test_document_question_answering(
    authenticated_client,
    db_session,
    monkeypatch,
):
    import app.api.documents as documents_api
    from app.models import Document

    subject_response = authenticated_client.post(
        "/api/subjects/",
        json={"name": "Q&A Subject"},
    )
    subject_id = subject_response.json()["id"]

    document_response = authenticated_client.post(
        "/api/documents/",
        json={
            "title": "Python Notes",
            "file_name": "python.pdf",
            "file_path": "uploads/python.pdf",
            "subject_id": subject_id,
        },
    )
    document_id = document_response.json()["id"]

    document = db_session.query(Document).filter(
        Document.id == document_id
    ).first()
    document.extracted_text = "Python supports object-oriented programming."
    db_session.commit()

    async def mock_generate_text(prompt):
        assert "Python supports object-oriented programming." in prompt
        assert "What programming paradigm does Python support?" in prompt
        return "Python supports object-oriented programming."

    monkeypatch.setattr(
        documents_api,
        "generate_text",
        mock_generate_text,
    )

    response = authenticated_client.post(
        f"/api/documents/{document_id}/ask",
        json={
            "question": "What programming paradigm does Python support?"
        },
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == document_id
    assert response.json()["title"] == "Python Notes"
    assert response.json()["question"] == (
        "What programming paradigm does Python support?"
    )
    assert response.json()["answer"] == (
        "Python supports object-oriented programming."
    )


def test_document_question_answering_rejects_empty_text(
    authenticated_client,
):
    subject_response = authenticated_client.post(
        "/api/subjects/",
        json={"name": "Empty Q&A Subject"},
    )
    subject_id = subject_response.json()["id"]

    document_response = authenticated_client.post(
        "/api/documents/",
        json={
            "title": "Empty Notes",
            "file_name": "empty.pdf",
            "file_path": "uploads/empty.pdf",
            "subject_id": subject_id,
        },
    )
    document_id = document_response.json()["id"]

    response = authenticated_client.post(
        f"/api/documents/{document_id}/ask",
        json={"question": "What is this document about?"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "This document has no extractable text to answer questions from"
    )


def test_document_question_answering_handles_gemini_error(
    authenticated_client,
    db_session,
    monkeypatch,
):
    import app.api.documents as documents_api
    from app.models import Document

    subject_response = authenticated_client.post(
        "/api/subjects/",
        json={"name": "Q&A Error Subject"},
    )
    subject_id = subject_response.json()["id"]

    document_response = authenticated_client.post(
        "/api/documents/",
        json={
            "title": "Error Notes",
            "file_name": "error.pdf",
            "file_path": "uploads/error.pdf",
            "subject_id": subject_id,
        },
    )
    document_id = document_response.json()["id"]

    document = db_session.query(Document).filter(
        Document.id == document_id
    ).first()
    document.extracted_text = "Some study content."
    db_session.commit()

    async def mock_generate_text(prompt):
        raise RuntimeError("Gemini unavailable")

    monkeypatch.setattr(
        documents_api,
        "generate_text",
        mock_generate_text,
    )

    response = authenticated_client.post(
        f"/api/documents/{document_id}/ask",
        json={"question": "Explain the content."},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI question-answering service is currently unavailable"
    )


def test_document_question_answering_rejects_another_users_document(
    client,
    db_session,
):
    first_user = User(
        full_name="First Q&A User",
        email="first-qa@example.com",
        hashed_password="test-hash",
        is_active=True,
    )
    second_user = User(
        full_name="Second Q&A User",
        email="second-qa@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    db_session.add_all([first_user, second_user])
    db_session.commit()
    db_session.refresh(first_user)
    db_session.refresh(second_user)

    app.dependency_overrides[get_current_user] = lambda: first_user

    subject_response = client.post(
        "/api/subjects/",
        json={"name": "Private Q&A Subject"},
    )
    assert subject_response.status_code == 201
    subject_id = subject_response.json()["id"]

    document_response = client.post(
        "/api/documents/",
        json={
            "title": "Private Notes",
            "file_name": "private.pdf",
            "file_path": "uploads/private.pdf",
            "subject_id": subject_id,
        },
    )
    assert document_response.status_code == 201
    document_id = document_response.json()["id"]

    app.dependency_overrides[get_current_user] = lambda: second_user

    response = client.post(
        f"/api/documents/{document_id}/ask",
        json={"question": "What is in this document?"},
    )

    assert response.status_code == 404
