from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models import PlannerTask, User
from app.schemas import PlannerTaskCreate, PlannerTaskUpdate, PlannerTaskResponse

router = APIRouter(prefix="/planner", tags=["Planner"])


def get_owned_task(db: Session, task_id: int, user_id: int):
    return db.query(PlannerTask).filter(
        PlannerTask.id == task_id,
        PlannerTask.user_id == user_id
    ).first()


@router.post("/", response_model=PlannerTaskResponse, status_code=201)
def create_task(
    task_data: PlannerTaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = task_data.model_dump()
    data["user_id"] = current_user.id

    task = PlannerTask(**data)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/", response_model=list[PlannerTaskResponse])
def get_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(PlannerTask).filter(
        PlannerTask.user_id == current_user.id
    ).order_by(PlannerTask.due_date.asc()).all()


@router.get("/{task_id}", response_model=PlannerTaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = get_owned_task(db, task_id, current_user.id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return task


@router.patch("/{task_id}", response_model=PlannerTaskResponse)
def update_task(
    task_id: int,
    task_data: PlannerTaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = get_owned_task(db, task_id, current_user.id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    for key, value in task_data.model_dump(exclude_unset=True).items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = get_owned_task(db, task_id, current_user.id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    db.delete(task)
    db.commit()
