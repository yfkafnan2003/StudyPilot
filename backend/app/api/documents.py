from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models import Document, Subject, User
from app.schemas import DocumentCreate, DocumentResponse

router = APIRouter(prefix="/documents", tags=["Documents"])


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


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_owned_document(db, document_id, current_user.id)

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    db.delete(document)
    db.commit()
