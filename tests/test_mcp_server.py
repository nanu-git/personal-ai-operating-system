import json
from unittest.mock import Mock

from mcp_server import server


def parse(result):
    return json.loads(result)


def test_list_documents(monkeypatch):
    collection = Mock()
    collection.get.return_value = {
        "metadatas": [
            {"document_id": "doc-1", "file_name": "policy.pdf", "page_number": 1},
            {"document_id": "doc-1", "file_name": "policy.pdf", "page_number": 2},
            {"document_id": "doc-1", "file_name": "policy.pdf", "page_number": 2},
        ]
    }
    monkeypatch.setattr(server, "document_collection", collection)

    result = parse(server.list_documents())

    assert result["total_documents"] == 1
    assert result["documents"][0]["page_count"] == 2
    assert result["documents"][0]["chunk_count"] == 3


def test_search_knowledge(monkeypatch):
    search = Mock(return_value=[{"content": "Relevant result"}])
    monkeypatch.setattr(server, "search_documents", search)

    result = parse(server.search_knowledge("insurance policy", 3))

    assert result["results_found"] == 1
    search.assert_called_once_with("insurance policy", results_count=3)


def test_search_knowledge_rejects_empty_question():
    result = parse(server.search_knowledge("   "))
    assert "error" in result


def test_ask_question(monkeypatch):
    generate = Mock(return_value={"answer": "Test answer"})
    monkeypatch.setattr(server, "generate_answer", generate)

    result = parse(server.ask_question("What is covered?", "doc-1"))

    assert result["answer"] == "Test answer"
    generate.assert_called_once_with(
        "What is covered?",
        document_id="doc-1",
        conversation_history=[]
    )


def test_ask_question_rejects_empty_question():
    result = parse(server.ask_question(" "))
    assert "error" in result


def test_summarize_document(monkeypatch):
    summarize = Mock(return_value={"summary": "Test summary"})
    monkeypatch.setattr(server, "summarize_document_service", summarize)

    result = parse(server.summarize_document("doc-1"))

    assert result["summary"] == "Test summary"
    summarize.assert_called_once_with("doc-1")


def test_summarize_document_rejects_empty_id():
    result = parse(server.summarize_document(" "))
    assert "error" in result


def test_list_conversations(monkeypatch):
    manager = Mock()
    manager.list_conversations.return_value = [{"conversation_id": "c-1"}]
    monkeypatch.setattr(server, "conversation_manager", manager)

    result = parse(server.list_conversations(10))

    assert result["total_conversations"] == 1
    manager.list_conversations.assert_called_once_with(limit=10)


def test_get_conversation(monkeypatch):
    manager = Mock()
    manager.get_conversation.return_value = {"conversation_id": "c-1"}
    monkeypatch.setattr(server, "conversation_manager", manager)

    result = parse(server.get_conversation("c-1"))

    assert result["conversation_id"] == "c-1"


def test_get_conversation_not_found(monkeypatch):
    manager = Mock()
    manager.get_conversation.return_value = None
    monkeypatch.setattr(server, "conversation_manager", manager)

    result = parse(server.get_conversation("missing"))

    assert result["error"] == "Conversation not found."


def test_rename_conversation(monkeypatch):
    manager = Mock()
    manager.rename_conversation.return_value = True
    monkeypatch.setattr(server, "conversation_manager", manager)

    result = parse(server.rename_conversation("c-1", " New title "))

    assert result["success"] is True
    assert result["new_title"] == "New title"
    manager.rename_conversation.assert_called_once_with("c-1", " New title ")


def test_rename_conversation_rejects_empty_title():
    result = parse(server.rename_conversation("c-1", " "))
    assert "error" in result


def test_save_memory(monkeypatch):
    save = Mock(return_value={"memory_id": "m-1"})
    monkeypatch.setattr(server, "save_memory_service", save)

    result = parse(server.save_memory(
        "Test memory",
        category="testing",
        project_name="PAIOS"
    ))

    assert result["success"] is True
    assert result["memory"]["memory_id"] == "m-1"
    save.assert_called_once_with(
        content="Test memory",
        category="testing",
        source="user_input",
        memory_type="personal",
        project_name="PAIOS"
    )


def test_save_memory_handles_validation_error(monkeypatch):
    monkeypatch.setattr(
        server,
        "save_memory_service",
        Mock(side_effect=ValueError("Invalid content"))
    )

    result = parse(server.save_memory(""))

    assert result["error"] == "Invalid content"


def test_search_memories(monkeypatch):
    search = Mock(return_value=[{"memory_id": "m-1"}])
    monkeypatch.setattr(server, "search_memories_service", search)

    result = parse(server.search_memories(
        "test query",
        category="testing",
        memory_type="personal",
        project_name="PAIOS"
    ))

    assert result["results_found"] == 1
    assert result["filters"]["category"] == "testing"
    search.assert_called_once_with(
        query="test query",
        results_count=5,
        category="testing",
        memory_type="personal",
        project_name="PAIOS"
    )


def test_get_memory(monkeypatch):
    memory = {"memory_id": "m-1", "content": "Test"}
    monkeypatch.setattr(
        server, "get_memory_service", Mock(return_value=memory)
    )

    result = parse(server.get_memory("m-1"))

    assert result["success"] is True
    assert result["memory"]["content"] == "Test"


def test_get_memory_not_found(monkeypatch):
    monkeypatch.setattr(
        server, "get_memory_service", Mock(return_value=None)
    )

    result = parse(server.get_memory("missing"))

    assert result["error"] == "Memory not found."


def test_update_memory(monkeypatch):
    updated = {"memory_id": "m-1", "content": "Updated"}
    update = Mock(return_value=True)
    get = Mock(return_value=updated)

    monkeypatch.setattr(server, "update_memory_service", update)
    monkeypatch.setattr(server, "get_memory_service", get)

    result = parse(server.update_memory("m-1", content="Updated"))

    assert result["success"] is True
    assert result["memory"]["content"] == "Updated"
    update.assert_called_once_with(
        memory_id="m-1",
        content="Updated",
        category=None,
        memory_type=None,
        project_name=None
    )


def test_delete_memory(monkeypatch):
    delete = Mock(return_value=True)
    monkeypatch.setattr(server, "delete_memory_service", delete)

    result = parse(server.delete_memory("m-1"))

    assert result["success"] is True
    assert result["memory_id"] == "m-1"
    delete.assert_called_once_with("m-1")


def test_delete_memory_not_found(monkeypatch):
    monkeypatch.setattr(
        server, "delete_memory_service", Mock(return_value=False)
    )

    result = parse(server.delete_memory("missing"))

    assert result["error"] == "Memory not found."
