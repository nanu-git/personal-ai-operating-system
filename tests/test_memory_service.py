from unittest.mock import MagicMock
from uuid import UUID

import pytest

from services import memory_service


def test_save_memory_creates_memory_with_valid_metadata(monkeypatch):
    collection = MagicMock()
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    result = memory_service.save_memory(
        content="  My project uses Python and FastAPI.  ",
        category="Technical Skills",
        memory_type="project",
        project_name="PAIOS",
        source="user_input",
        evidence_level="personal_contribution",
    )

    # Verify the returned memory
    assert result["content"] == "My project uses Python and FastAPI."
    assert result["metadata"]["memory_type"] == "project"
    assert result["metadata"]["category"] == "technical skills"
    assert result["metadata"]["project_name"] == "PAIOS"
    assert result["metadata"]["source"] == "user_input"
    assert result["metadata"]["evidence_level"] == "personal_contribution"

    # Verify the generated ID is a valid UUID
    UUID(result["memory_id"])

    # Verify ChromaDB received the correct data
    collection.add.assert_called_once()

    call_arguments = collection.add.call_args.kwargs

    assert call_arguments["ids"] == [result["memory_id"]]
    assert call_arguments["documents"] == [
        "My project uses Python and FastAPI."
    ]
    assert call_arguments["metadatas"] == [result["metadata"]]


def test_save_memory_rejects_empty_content(monkeypatch):
    collection = MagicMock()
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    with pytest.raises(ValueError, match="Memory content cannot be empty"):
        memory_service.save_memory(content="   ")

    collection.add.assert_not_called()


def test_save_memory_rejects_invalid_memory_type(monkeypatch):
    collection = MagicMock()
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    with pytest.raises(ValueError, match="Invalid memory type"):
        memory_service.save_memory(
            content="Test memory",
            memory_type="invalid_type",
        )

    collection.add.assert_not_called()

def test_get_memory_returns_existing_memory(monkeypatch):
    collection = MagicMock()
    collection.get.return_value = {
        "ids": ["memory-123"],
        "documents": ["Python is my primary backend language."],
        "metadatas": [{
            "memory_type": "personal",
            "category": "skills",
            "source": "user_input",
            "evidence_level": "unverified",
            "created_at": "2026-12-06T00:00:00+00:00",
            "updated_at": "2026-12-06T00:00:00+00:00",
        }],
    }
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    result = memory_service.get_memory("memory-123")

    assert result is not None
    assert result["memory_id"] == "memory-123"
    assert result["content"] == "Python is my primary backend language."
    assert result["memory_type"] == "personal"
    assert result["category"] == "skills"

    collection.get.assert_called_once_with(
        ids=["memory-123"],
        include=["documents", "metadatas"],
    )


def test_get_memory_returns_none_when_not_found(monkeypatch):
    collection = MagicMock()
    collection.get.return_value = {
        "ids": [],
        "documents": [],
        "metadatas": [],
    }
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    result = memory_service.get_memory("missing-memory")

    assert result is None

def test_search_memories_returns_matching_results(monkeypatch):
    collection = MagicMock()
    collection.count.return_value = 2
    collection.query.return_value = {
        "ids": [["memory-1", "memory-2"]],
        "documents": [[
            "Python backend development",
            "FastAPI project experience",
        ]],
        "metadatas": [[
            {"memory_type": "project", "category": "skills"},
            {"memory_type": "personal", "category": "career"},
        ]],
        "distances": [[0.2, 0.4]],
    }
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    results = memory_service.search_memories(
        query="Python backend",
        results_count=2,
    )

    assert len(results) == 2
    assert results[0]["memory_id"] == "memory-1"
    assert results[0]["content"] == "Python backend development"
    assert results[0]["distance"] == 0.2
    assert results[1]["memory_id"] == "memory-2"

    collection.query.assert_called_once()


def test_search_memories_excludes_results_beyond_threshold(monkeypatch):
    collection = MagicMock()
    collection.count.return_value = 2
    collection.query.return_value = {
        "ids": [["memory-1", "memory-2"]],
        "documents": [["Relevant memory", "Less relevant memory"]],
        "metadatas": [[{}, {}]],
        "distances": [[0.3, 1.5]],
    }
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    results = memory_service.search_memories(
        query="test query",
        relevance_threshold=1.0,
    )

    assert len(results) == 1
    assert results[0]["memory_id"] == "memory-1"


def test_search_memories_applies_metadata_filters(monkeypatch):
    collection = MagicMock()
    collection.count.return_value = 1
    collection.query.return_value = {
        "ids": [["memory-1"]],
        "documents": [["PAIOS project memory"]],
        "metadatas": [[{
            "memory_type": "project",
            "category": "technical",
        }]],
        "distances": [[0.2]],
    }
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    memory_service.search_memories(
        query="project",
        memory_type="project",
        category="Technical",
    )

    query_arguments = collection.query.call_args.kwargs

    assert query_arguments["where"] == {
        "$and": [
            {"memory_type": "project"},
            {"category": "technical"},
        ]
    }


def test_search_memories_returns_empty_when_collection_is_empty(monkeypatch):
    collection = MagicMock()
    collection.count.return_value = 0
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    results = memory_service.search_memories("Python")

    assert results == []
    collection.query.assert_not_called()


def test_search_memories_rejects_invalid_parameters(monkeypatch):
    collection = MagicMock()
    monkeypatch.setattr(memory_service, "memory_collection", collection)

    with pytest.raises(ValueError, match="Results count must be at least 1"):
        memory_service.search_memories("Python", results_count=0)

    with pytest.raises(ValueError, match="Relevance threshold cannot be negative"):
        memory_service.search_memories("Python", relevance_threshold=-1)

    collection.query.assert_not_called()
