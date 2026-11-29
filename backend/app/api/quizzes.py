from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models import Quiz, Question, Subject, User
from app.schemas import QuizCreate, QuizResponse, QuestionCreate, QuestionResponse

router = APIRouter(tags=["Quizzes and Questions"])


def get_owned_quiz(db: Session, quiz_id: int, user_id: int):
    return (
        db.query(Quiz)
        .join(Subject, Quiz.subject_id == Subject.id)
        .filter(Quiz.id == quiz_id, Subject.user_id == user_id)
        .first()
    )


@router.post("/subjects/{subject_id}/quizzes", response_model=QuizResponse, status_code=201)
def create_quiz(
    subject_id: int,
    quiz_data: QuizCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = db.query(Subject).filter(
        Subject.id == subject_id,
        Subject.user_id == current_user.id,
    ).first()

    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found")

    quiz = Quiz(
        title=quiz_data.title,
        total_questions=quiz_data.total_questions,
        subject_id=subject_id,
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return quiz


@router.get("/subjects/{subject_id}/quizzes", response_model=list[QuizResponse])
def get_subject_quizzes(
    subject_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = db.query(Subject).filter(
        Subject.id == subject_id,
        Subject.user_id == current_user.id,
    ).first()

    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found")

    return db.query(Quiz).filter(Quiz.subject_id == subject_id).all()


@router.get("/quizzes/{quiz_id}", response_model=QuizResponse)
def get_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quiz = get_owned_quiz(db, quiz_id, current_user.id)

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found")

    return quiz


@router.delete("/quizzes/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quiz = get_owned_quiz(db, quiz_id, current_user.id)

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found")

    db.delete(quiz)
    db.commit()


@router.post("/quizzes/{quiz_id}/questions", response_model=QuestionResponse, status_code=201)
def create_question(
    quiz_id: int,
    question_data: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quiz = get_owned_quiz(db, quiz_id, current_user.id)

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found")

    question = Question(
        **question_data.model_dump(exclude={"quiz_id"}),
        quiz_id=quiz_id,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@router.get("/quizzes/{quiz_id}/questions", response_model=list[QuestionResponse])
def get_questions(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quiz = get_owned_quiz(db, quiz_id, current_user.id)

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found")

    return db.query(Question).filter(Question.quiz_id == quiz_id).all()


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    question = (
        db.query(Question)
        .join(Quiz, Question.quiz_id == Quiz.id)
        .join(Subject, Quiz.subject_id == Subject.id)
        .filter(
            Question.id == question_id,
            Subject.user_id == current_user.id,
        )
        .first()
    )

    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    db.delete(question)
    db.commit()
