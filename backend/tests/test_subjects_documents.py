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
