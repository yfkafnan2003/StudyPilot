from pydantic import BaseModel, Field

from app.schemas.quiz import QuizResponse
from app.schemas.question import QuestionResponse


class QuizGenerationRequest(BaseModel):
    question_count: int = Field(default=10, ge=1, le=20)


class GeneratedQuestion(BaseModel):
    question_text: str = Field(min_length=1)
    option_a: str = Field(min_length=1)
    option_b: str = Field(min_length=1)
    option_c: str = Field(min_length=1)
    option_d: str = Field(min_length=1)
    correct_answer: str = Field(pattern="^[ABCD]$")
    explanation: str | None = None


class QuizGenerationResponse(BaseModel):
    quiz: QuizResponse
    questions: list[QuestionResponse]
