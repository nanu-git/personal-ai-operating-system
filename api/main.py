import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.exceptions import (
    global_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from api.middleware import RequestLoggingMiddleware
from api.routers import auth, chat, documents, health, memories, questions
from api.schemas.document import DocumentUploadResponse
from api.schemas.question import QuestionResponse
from core.config import settings
from core.logging_config import configure_logging

configure_logging()

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    description="A local AI assistant for personal memories, documents, and knowledge.",
    version=settings.app_version,
)

# Middleware
app.add_middleware(RequestLoggingMiddleware)

# Global exception handlers
app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler,
)
app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)
app.add_exception_handler(
    Exception,
    global_exception_handler,
)

# Versioned API routes
app.include_router(documents.router, prefix="/api/v1")
app.include_router(questions.router, prefix="/api/v1")
app.include_router(health.router, prefix="/health")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(memories.router, prefix="/api/v1")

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
        "message": "Personal AI Operating System API is running!",
        "version": app.version,
        "docs": "/docs",
        "health": "/health/live",
    }