import os
import uuid
import pymupdf as fitz

from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models import Document, Subject, User
from app.schemas import (
    DocumentCreate,
    DocumentResponse,
    DocumentSummaryResponse,
    DocumentQuestionRequest,
    DocumentAnswerResponse,
)
from app.services.gemini_service import generate_text

router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024


def get_owned_document(db: Session, document_id: int, user_id: int):
    return (
        db.query(Document)
        .join(Subject, Document.subject_id == Subject.id)
        .filter(
            Document.id == document_id,
            Subject.user_id == user_id,
        )
        .first()
    )


@router.post("/", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def create_document(
    document_data: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = db.query(Subject).filter(
        Subject.id == document_data.subject_id,
        Subject.user_id == current_user.id,
    ).first()

    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found")

    document = Document(**document_data.model_dump())
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    subject_id: int = Form(...),
    file: UploadFile = File(...),
    title: str = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = db.query(Subject).filter(
        Subject.id == subject_id,
        Subject.user_id == current_user.id,
    ).first()

    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found")

    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="PDF must be 20 MB or smaller")

    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Invalid PDF file")

    stored_name = f"{uuid.uuid4().hex}.pdf"
    file_path = UPLOAD_DIR / stored_name

    try:
        pdf = fitz.open(stream=content, filetype="pdf")
        extracted_text = "\n".join(page.get_text() for page in pdf)
        pdf.close()

        file_path.write_bytes(content)

        document = Document(
            title=title or Path(file.filename).stem,
            file_name=file.filename,
            file_path=str(file_path),
            file_type="application/pdf",
            file_size=len(content),
            extracted_text=extracted_text,
            subject_id=subject_id,
        )

        db.add(document)
        db.commit()
        db.refresh(document)
        return document

    except Exception as exc:
        if file_path.exists():
            file_path.unlink()

        db.rollback()
        if isinstance(exc, HTTPException):
            raise exc
        raise HTTPException(status_code=400, detail="Could not process this PDF")


@router.get("/", response_model=list[DocumentResponse])
def get_documents(
    subject_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Document)
        .join(Subject, Document.subject_id == Subject.id)
        .filter(Subject.user_id == current_user.id)
    )

    if subject_id is not None:
        query = query.filter(Document.subject_id == subject_id)

    return query.order_by(Document.created_at.desc()).all()


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_owned_document(db, document_id, current_user.id)

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    return document


@router.post(
    "/{document_id}/summarize",
    response_model=DocumentSummaryResponse,
)
async def summarize_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_owned_document(db, document_id, current_user.id)

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    extracted_text = (document.extracted_text or "").strip()

    if not extracted_text:
        raise HTTPException(
            status_code=422,
            detail="This document has no extractable text to summarize",
        )

    prompt = f"""
Summarize the following study document for a student.

Requirements:
- Identify the main topics and key concepts.
- Explain important points clearly.
- Use headings and bullet points where appropriate.
- Preserve important definitions and facts.
- Do not invent information not present in the document.

Document title: {document.title}

Document text:
{extracted_text}
"""

    try:
        summary = await generate_text(prompt)
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="AI summarization service is currently unavailable",
        )

    return DocumentSummaryResponse(
        document_id=document.id,
        title=document.title,
        summary=summary,
    )


@router.post(
    "/{document_id}/ask",
    response_model=DocumentAnswerResponse,
)
async def ask_document_question(
    document_id: int,
    question_data: DocumentQuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_owned_document(db, document_id, current_user.id)

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    extracted_text = (document.extracted_text or "").strip()

    if not extracted_text:
        raise HTTPException(
            status_code=422,
            detail="This document has no extractable text to answer questions from",
        )

    question = question_data.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty",
        )

    prompt = f"""
You are a helpful study assistant. Answer the student's question using
only the information in the provided study document.

Rules:
- Give a clear, accurate, student-friendly answer.
- Explain concepts in simple language when appropriate.
- Use relevant details and examples from the document.
- Do not invent facts or use unsupported outside information.
- If the document does not contain the answer, clearly say that
  the answer could not be found in the provided document.

Document title: {document.title}

Document text:
{extracted_text}

Student's question:
{question}
"""

    try:
        answer = await generate_text(prompt)
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="AI question-answering service is currently unavailable",
        )

    return DocumentAnswerResponse(
        document_id=document.id,
        title=document.title,
        question=question,
        answer=answer,
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_owned_document(db, document_id, current_user.id)

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    if document.file_path:
        path = Path(document.file_path)
        if path.exists():
            path.unlink()

    db.delete(document)
    db.commit()
