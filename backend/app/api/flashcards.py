from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models import Flashcard, Subject, User
from app.schemas import FlashcardCreate, FlashcardResponse

router = APIRouter(prefix="/flashcards", tags=["Flashcards"])


def get_owned_flashcard(db: Session, flashcard_id: int, user_id: int):
    return (
        db.query(Flashcard)
        .join(Subject, Flashcard.subject_id == Subject.id)
        .filter(
            Flashcard.id == flashcard_id,
            Subject.user_id == user_id,
        )
        .first()
    )


@router.post("/", response_model=FlashcardResponse, status_code=201)
def create_flashcard(
    flashcard_data: FlashcardCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = db.query(Subject).filter(
        Subject.id == flashcard_data.subject_id,
        Subject.user_id == current_user.id,
    ).first()

    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found")

    flashcard = Flashcard(**flashcard_data.model_dump())
    db.add(flashcard)
    db.commit()
    db.refresh(flashcard)
    return flashcard


@router.get("/", response_model=list[FlashcardResponse])
def get_flashcards(
    subject_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Flashcard)
        .join(Subject, Flashcard.subject_id == Subject.id)
        .filter(Subject.user_id == current_user.id)
    )

    if subject_id is not None:
        query = query.filter(Flashcard.subject_id == subject_id)

    return query.order_by(Flashcard.created_at.desc()).all()


@router.get("/{flashcard_id}", response_model=FlashcardResponse)
def get_flashcard(
    flashcard_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    flashcard = get_owned_flashcard(db, flashcard_id, current_user.id)

    if flashcard is None:
        raise HTTPException(status_code=404, detail="Flashcard not found")

    return flashcard


@router.delete("/{flashcard_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_flashcard(
    flashcard_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    flashcard = get_owned_flashcard(db, flashcard_id, current_user.id)

    if flashcard is None:
        raise HTTPException(status_code=404, detail="Flashcard not found")

    db.delete(flashcard)
    db.commit()
