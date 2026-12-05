from unittest.mock import MagicMock

from services.search_service import search_collection


def test_search_collection_preserves_chromadb_memory_id():
    collection = MagicMock()

    collection.count.return_value = 1
    collection.query.return_value = {
        "ids": [["memory-uuid-123"]],
        "documents": [["My project uses Python and FastAPI."]],
        "metadatas": [[
            {
                "memory_type": "project",
                "category": "technical_skills",
                "project_name": "PAIOS",
            }
        ]],
        "distances": [[0.25]],
    }

    results = search_collection(
        collection=collection,
        question="Which technologies does my project use?",
        source_type="memory",
    )

    assert len(results) == 1
    assert results[0]["id"] == "memory-uuid-123"
    assert results[0]["document"] == "My project uses Python and FastAPI."
    assert results[0]["metadata"]["project_name"] == "PAIOS"
