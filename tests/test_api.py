import logging
import os
import uuid

import pytest
from fastapi.testclient import TestClient

from api.dependencies import (
    get_answer_service,
    get_conversation_manager,
    get_document_service,
)
from api.main import app
from api.rate_limiter import (
    question_rate_limiter,
    upload_rate_limiter,
)
from api.routers import health
from core.config import settings
from services.conversation_service import ConversationManager


@pytest.fixture
def test_conversation_manager(tmp_path):
    return ConversationManager(
        database_path=tmp_path / "conversations.db"
    )


@pytest.fixture
def client(test_conversation_manager):
    question_rate_limiter.reset()
    upload_rate_limiter.reset()

    app.dependency_overrides[get_answer_service] = lambda: (
        lambda question, conversation_history=None: {
            "answer": "This is a test answer.",
            "sources": [],
        }
    )

    app.dependency_overrides[get_document_service] = lambda: (
        lambda path: {
            "document_id": "test-doc-123",
            "file_name": "test.pdf",
            "pages": ["Test page"],
            "chunk_count": 1,
        }
    )

    app.dependency_overrides[get_conversation_manager] = (
        lambda: test_conversation_manager
    )

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    question_rate_limiter.reset()
    upload_rate_limiter.reset()



def test_home(client):
    response = client.get("/")
    assert response.status_code == 200


@pytest.mark.parametrize(
    "endpoint",
    ["/api/v1/questions/ask", "/ask"],
)
def test_question_endpoints(client, endpoint):
    response = client.post(
        endpoint,
        json={"question": "What is Python?"},
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "This is a test answer."


@pytest.mark.parametrize(
    "endpoint",
    ["/api/v1/documents/upload", "/upload"],
)
def test_upload_endpoints(client, endpoint):
    response = client.post(
        endpoint,
        files={
            "file": (
                "test.pdf",
                b"%PDF-1.4 test content",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == "test-doc-123"


def test_question_rejects_empty_input(client):
    response = client.post(
        "/api/v1/questions/ask",
        json={"question": "   "},
    )

    assert response.status_code == 422


def test_upload_rejects_non_pdf(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "test.txt",
                b"Not a PDF",
                "text/plain",
            )
        },
    )

    assert response.status_code == 400



def test_health_endpoints(client, monkeypatch):
    monkeypatch.setattr(health, "check_ollama", lambda: True)
    monkeypatch.setattr(health, "check_chromadb", lambda: True)

    assert client.get("/health/live").status_code == 200

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_readiness_fails_when_ollama_is_unavailable(client, monkeypatch):
    monkeypatch.setattr(health, "check_ollama", lambda: False)
    monkeypatch.setattr(health, "check_chromadb", lambda: True)

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["dependencies"]["ollama"] == "unavailable"


def test_readiness_fails_when_chromadb_is_unavailable(client, monkeypatch):
    monkeypatch.setattr(health, "check_ollama", lambda: True)
    monkeypatch.setattr(health, "check_chromadb", lambda: False)

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["dependencies"]["chromadb"] == "unavailable"


# Request tracking tests

def test_request_id_header(client):
    response = client.get("/")

    request_id = response.headers.get("X-Request-ID")

    assert request_id is not None
    assert str(uuid.UUID(request_id)) == request_id


def test_request_logging(client, caplog):
    with caplog.at_level(logging.INFO):
        response = client.get("/")

    assert response.status_code == 200
    assert "Request completed" in caplog.text
    assert "GET" in caplog.text


# Exception handling tests

def test_http_exception_response(client):
    response = client.get("/does-not-exist")

    assert response.status_code == 404

    body = response.json()

    assert body["error"]["code"] == "http_error"
    assert body["error"]["message"] == "Not Found"
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]


def test_validation_exception_response(client):
    response = client.post(
        "/api/v1/questions/ask",
        json={"question": "   "},
    )

    assert response.status_code == 422

    body = response.json()

    assert body["error"]["code"] == "validation_error"
    assert body["error"]["message"] == "Request validation failed."
    assert body["error"]["details"]
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]


def test_global_exception_handler(client, caplog):
    def failing_answer_service(question, conversation_history=None):
        raise RuntimeError("Simulated internal failure")

    app.dependency_overrides[get_answer_service] = (
        lambda: failing_answer_service
    )

    with caplog.at_level(logging.ERROR):
        response = client.post(
            "/api/v1/questions/ask",
            json={"question": "Test exception handling"},
        )

    assert response.status_code == 500

    body = response.json()

    assert body["error"]["code"] == "internal_server_error"
    assert body["error"]["message"] == "An unexpected error occurred."
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]

    assert "Unhandled application exception" in caplog.text
    assert "Simulated internal failure" in caplog.text


def test_upload_rejects_empty_file(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert response.json()["error"]["message"] == "Uploaded file is empty."


def test_upload_rejects_invalid_pdf_signature(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "invalid.pdf",
                b"This is not a PDF file",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_oversized_file(client, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_size", 5)

    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "large.pdf",
                b"%PDF-1.4 this file is too large",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 413


def test_upload_rejects_invalid_filename(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "document.txt",
                b"%PDF-1.4 test content",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 400


def test_temporary_file_removed_after_upload(client):
    captured_paths = []

    def document_service(path):
        captured_paths.append(path)

        return {
            "document_id": "test-doc-123",
            "file_name": "test.pdf",
            "pages": ["Test page"],
            "chunk_count": 1,
        }

    app.dependency_overrides[get_document_service] = (
        lambda: document_service
    )

    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "test.pdf",
                b"%PDF-1.4 test content",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 200
    assert len(captured_paths) == 1
    assert not os.path.exists(captured_paths[0])


def test_question_rate_limit(client, monkeypatch):
    question_rate_limiter.reset()
    monkeypatch.setattr(question_rate_limiter, "limit", 2)

    try:
        for _ in range(2):
            response = client.post(
                "/api/v1/questions/ask",
                json={"question": "What is Python?"},
            )
            assert response.status_code == 200

        response = client.post(
            "/api/v1/questions/ask",
            json={"question": "What is FastAPI?"},
        )

        assert response.status_code == 429
        assert response.headers.get("Retry-After") is not None
        assert response.json()["error"]["code"] == "http_error"

    finally:
        question_rate_limiter.reset()


def test_upload_rate_limit(client, monkeypatch):
    upload_rate_limiter.reset()
    monkeypatch.setattr(upload_rate_limiter, "limit", 1)

    try:
        file_data = {
            "file": (
                "test.pdf",
                b"%PDF-1.4 test content",
                "application/pdf",
            )
        }

        first_response = client.post(
            "/api/v1/documents/upload",
            files=file_data,
        )

        assert first_response.status_code == 200

        second_response = client.post(
            "/api/v1/documents/upload",
            files=file_data,
        )

        assert second_response.status_code == 429
        assert second_response.headers.get("Retry-After") is not None
        assert second_response.json()["error"]["code"] == "http_error"

    finally:
        upload_rate_limiter.reset()


def test_question_creates_and_persists_conversation(
    client,
    test_conversation_manager,
):
    response = client.post(
        "/api/v1/questions/ask",
        json={"question": "What is Python?"},
    )

    assert response.status_code == 200

    conversation_id = response.json()["conversation_id"]
    assert str(uuid.UUID(conversation_id)) == conversation_id

    history = test_conversation_manager.get_history(conversation_id)

    assert history == [
        {"role": "user", "content": "What is Python?"},
        {"role": "assistant", "content": "This is a test answer."},
    ]


def test_question_reuses_existing_conversation(
    client,
    test_conversation_manager,
):
    first_response = client.post(
        "/api/v1/questions/ask",
        json={"question": "What is Python?"},
    )

    conversation_id = first_response.json()["conversation_id"]

    second_response = client.post(
        "/api/v1/questions/ask",
        json={
            "question": "What is FastAPI?",
            "conversation_id": conversation_id,
        },
    )

    assert second_response.status_code == 200
    assert second_response.json()["conversation_id"] == conversation_id

    history = test_conversation_manager.get_history(conversation_id)

    assert len(history) == 4
    assert history[0]["content"] == "What is Python?"
    assert history[2]["content"] == "What is FastAPI?"


def test_conversations_are_isolated(
    client,
    test_conversation_manager,
):
    first_response = client.post(
        "/api/v1/questions/ask",
        json={"question": "Question one"},
    )

    second_response = client.post(
        "/api/v1/questions/ask",
        json={"question": "Question two"},
    )

    first_id = first_response.json()["conversation_id"]
    second_id = second_response.json()["conversation_id"]

    assert first_id != second_id

    first_history = test_conversation_manager.get_history(first_id)
    second_history = test_conversation_manager.get_history(second_id)

    assert len(first_history) == 2
    assert len(second_history) == 2
    assert first_history[0]["content"] == "Question one"
    assert second_history[0]["content"] == "Question two"

def test_failed_answer_does_not_save_messages(
    client,
    test_conversation_manager,
):
    conversation_id = str(uuid.uuid4())

    def failing_answer_service(question, conversation_history=None):
        raise RuntimeError("Ollama unavailable")

    app.dependency_overrides[get_answer_service] = (
        lambda: failing_answer_service
    )

    response = client.post(
        "/api/v1/questions/ask",
        json={
            "question": "What is Python?",
            "conversation_id": conversation_id,
        },
    )

    assert response.status_code == 500
    assert test_conversation_manager.get_history(conversation_id) == []