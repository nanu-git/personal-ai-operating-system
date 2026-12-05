from services import answer_service


def test_generate_answer_preserves_memory_id_in_sources(monkeypatch):
    memory_id = "memory-uuid-123"

    search_results = [
        {
            "id": memory_id,
            "document": "My project uses Python and FastAPI.",
            "metadata": {
                "memory_type": "project",
                "category": "technical_skills",
                "project_name": "PAIOS",
                "source": "user_input",
            },
            "distance": 0.25,
            "source_type": "memory",
        }
    ]

    monkeypatch.setattr(
        answer_service,
        "search_documents",
        lambda *args, **kwargs: search_results,
    )

    monkeypatch.setattr(
        answer_service,
        "generate_local_response",
        lambda prompt: "The project uses Python and FastAPI.",
    )

    result = answer_service.generate_answer(
        "Which technologies does my project use?"
    )

    assert result["answer"] == "The project uses Python and FastAPI."
    assert len(result["sources"]) == 1
    assert result["sources"][0]["source_type"] == "memory"
    assert result["sources"][0]["memory_id"] == memory_id
    assert result["sources"][0]["project_name"] == "PAIOS"
