from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models import StudyProgress, User
from app.schemas import StudyProgressCreate, StudyProgressResponse

router = APIRouter(prefix="/progress", tags=["Study Progress"])


def get_owned_progress(db: Session, progress_id: int, user_id: int):
    return db.query(StudyProgress).filter(
        StudyProgress.id == progress_id,
        StudyProgress.user_id == user_id
    ).first()


@router.post("/", response_model=StudyProgressResponse, status_code=201)
def create_progress(
    progress_data: StudyProgressCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    progress = StudyProgress(
        **progress_data.model_dump(),
        user_id=current_user.id,
    )

    db.add(progress)
    db.commit()
    db.refresh(progress)
    return progress


@router.get("/", response_model=list[StudyProgressResponse])
def get_progress_entries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(StudyProgress).filter(
        StudyProgress.user_id == current_user.id
    ).order_by(StudyProgress.study_date.desc()).all()


@router.get("/{progress_id}", response_model=StudyProgressResponse)
def get_progress_entry(
    progress_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    progress = get_owned_progress(db, progress_id, current_user.id)

    if progress is None:
        raise HTTPException(status_code=404, detail="Progress entry not found")

    return progress


@router.delete("/{progress_id}", status_code=204)
def delete_progress_entry(
    progress_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    progress = get_owned_progress(db, progress_id, current_user.id)

    if progress is None:
        raise HTTPException(status_code=404, detail="Progress entry not found")

    db.delete(progress)
    db.commit()
