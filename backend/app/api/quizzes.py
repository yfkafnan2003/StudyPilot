import json
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models import Quiz, Question, Subject, User, Document
from app.schemas import (
    QuizCreate,
    QuizResponse,
    QuestionCreate,
    QuestionResponse,
    QuizGenerationRequest,
    QuizGenerationResponse,
)
from app.schemas.quiz_generation import GeneratedQuestion
from app.services.gemini_service import generate_text

router = APIRouter(tags=["Quizzes and Questions"])
logger = logging.getLogger(__name__)


def get_owned_quiz(db: Session, quiz_id: int, user_id: int):
    return (
        db.query(Quiz)
        .join(Subject, Quiz.subject_id == Subject.id)
        .filter(Quiz.id == quiz_id, Subject.user_id == user_id)
        .first()
    )


@router.post(
    "/documents/{document_id}/generate-quiz",
    response_model=QuizGenerationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_document_quiz(
    document_id: int,
    request: QuizGenerationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = (
        db.query(Document)
        .join(Subject, Document.subject_id == Subject.id)
        .filter(
            Document.id == document_id,
            Subject.user_id == current_user.id,
        )
        .first()
    )

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    if not document.extracted_text or not document.extracted_text.strip():
        raise HTTPException(
            status_code=422,
            detail="Document has no extracted text",
        )

    prompt = f"""
You are an educational quiz generator.

Create exactly {request.question_count} multiple-choice questions
using only the source material below.

Return ONLY a valid JSON array. Do not include Markdown fences
or any text outside the JSON.

Every array item must contain these fields:
- question_text: a clear question
- option_a: first answer option
- option_b: second answer option
- option_c: third answer option
- option_d: fourth answer option
- correct_answer: exactly one of A, B, C, or D
- explanation: a short explanation of the correct answer

Requirements:
- Every question must have exactly four distinct options.
- Exactly one option must be correct.
- Questions must be based on the provided document.
- Avoid duplicate questions.
- Do not invent facts outside the source material.

Source material:
{document.extracted_text}
"""

    try:
        ai_response = await generate_text(prompt)
        generated_data = json.loads(ai_response)

        if not isinstance(generated_data, list):
            raise ValueError("AI response must be a JSON array")

        if len(generated_data) != request.question_count:
            raise ValueError("AI returned an incorrect number of questions")

        validated_questions = [
            GeneratedQuestion.model_validate(item)
            for item in generated_data
        ]

    except HTTPException:
        raise
    except (json.JSONDecodeError, ValueError, ValidationError, TypeError):
        raise HTTPException(
            status_code=502,
            detail="AI returned an invalid quiz response",
        )
    except Exception:
        logger.exception("AI quiz generation failed for document %s", document_id)
        raise HTTPException(
            status_code=502,
            detail="AI quiz generation failed. Check backend logs for details.",
        )

    quiz = Quiz(
        title=f"{document.title} - AI Quiz"[:255],
        total_questions=len(validated_questions),
        subject_id=document.subject_id,
    )

    try:
        db.add(quiz)
        db.flush()

        questions = [
            Question(
                **item.model_dump(),
                quiz_id=quiz.id,
            )
            for item in validated_questions
        ]

        db.add_all(questions)
        db.commit()
        db.refresh(quiz)

        for question in questions:
            db.refresh(question)

        return {
            "quiz": quiz,
            "questions": questions,
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save the generated quiz",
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
