from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.api.subjects import router as subjects_router
from app.api.documents import router as documents_router
from app.api.quizzes import router as quizzes_router
from app.api.flashcards import router as flashcards_router
from app.api.planner import router as planner_router
from app.api.progress import router as progress_router

app = FastAPI(
    title="StudyPilot API",
    description="Backend API for the StudyPilot AI learning application.",
    version="1.0.0",
)

app.include_router(auth_router, prefix="/api")
app.include_router(subjects_router, prefix="/api")
app.include_router(documents_router, prefix="/api")
app.include_router(quizzes_router, prefix="/api")
app.include_router(flashcards_router, prefix="/api")
app.include_router(planner_router, prefix="/api")
app.include_router(progress_router, prefix="/api")


@app.get("/")
def root():
    return {"message": "Welcome to StudyPilot API", "status": "running"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "StudyPilot API"}
