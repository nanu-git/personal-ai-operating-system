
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

    with TestClient(app) as test_client:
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
