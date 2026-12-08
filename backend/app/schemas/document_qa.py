from pydantic import BaseModel, Field


class DocumentQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class DocumentAnswerResponse(BaseModel):
    document_id: int
    title: str
    question: str
    answer: str
