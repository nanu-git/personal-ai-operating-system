
from fastapi import FastAPI

from api.routers import documents, health, questions
from api.schemas.document import DocumentUploadResponse
from api.schemas.question import QuestionResponse

app = FastAPI(
    title="Personal AI Operating System",
    description="A local AI assistant for personal memories, documents, and knowledge.",
    version="2.0.0",
)

app.include_router(documents.router, prefix="/api/v1")
app.include_router(questions.router, prefix="/api/v1")
app.include_router(health.router, prefix="/health")

# Backward-compatible endpoints
app.add_api_route(
    "/upload",
    documents.upload_document,
    methods=["POST"],
    response_model=DocumentUploadResponse,
    tags=["Legacy"],
)

app.add_api_route(
    "/ask",
    questions.ask_question,
    methods=["POST"],
    response_model=QuestionResponse,
    tags=["Legacy"],
)


@app.get("/", tags=["Root"])
def home():
    return {
        "message": "Personal AI Memory Assistant API is running!",
        "version": app.version,
        "docs": "/docs",
        "health": "/health/live",
    }
