
import logging
import uuid

import pytest
from fastapi.testclient import TestClient

from api.dependencies import get_answer_service, get_document_service
from api.main import app


@pytest.fixture
def client():
    app.dependency_overrides[get_answer_service] = lambda: (
        lambda question: {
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

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client

    app.dependency_overrides.clear()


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


def test_health_endpoints(client):
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200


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
    def failing_answer_service(question):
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
