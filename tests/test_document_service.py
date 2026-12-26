from unittest.mock import MagicMock

from services import document_service


def _fake_collection(existing_metadatas=None):
    collection = MagicMock()
    collection.get.return_value = {
        "ids": ["doc-1_chunk_0"] if existing_metadatas else [],
        "metadatas": existing_metadatas or [],
    }
    return collection


def test_process_document_returns_existing_on_duplicate_hash(
    tmp_path, monkeypatch
):
    pdf = tmp_path / "policy.pdf"
    pdf.write_bytes(b"%PDF-fake")
    existing = [{
        "document_id": "doc-1",
        "file_name": "policy.pdf",
        "page_number": 1,
    }]
    monkeypatch.setattr(
        document_service, "document_collection",
        _fake_collection(existing),
    )
    result = document_service.process_document(str(pdf))
    assert result["duplicate"] is True
    assert result["document_id"] == "doc-1"
    assert result["chunk_count"] == 1


def test_process_document_rejects_empty_text_and_cleans_up(
    tmp_path, monkeypatch
):
    pdf = tmp_path / "scan.pdf"
    pdf.write_bytes(b"%PDF-fake")
    monkeypatch.setattr(
        document_service, "document_collection", _fake_collection()
    )
    monkeypatch.setattr(
        document_service, "ORIGINAL_FILES_DIR", tmp_path / "originals"
    )
    monkeypatch.setattr(
        document_service, "PROCESSED_DIR", tmp_path / "processed"
    )
    monkeypatch.setattr(
        document_service, "extract_text_from_pdf",
        lambda path: [{"page_number": 1, "text": "   "}],
    )
    assert document_service.process_document(str(pdf)) is None
    # No orphan copy of the rejected PDF is left behind.
    assert list((tmp_path / "originals").glob("*")) == []


def test_delete_document_removes_chunks_and_files(tmp_path, monkeypatch):
    collection = _fake_collection([{"document_id": "doc-1"}])
    monkeypatch.setattr(document_service, "document_collection", collection)
    originals = tmp_path / "originals"
    originals.mkdir()
    (originals / "doc-1_policy.pdf").write_bytes(b"%PDF-fake")
    processed = tmp_path / "processed"
    processed.mkdir()
    (processed / "doc-1.json").write_text("{}")
    monkeypatch.setattr(document_service, "ORIGINAL_FILES_DIR", originals)
    monkeypatch.setattr(document_service, "PROCESSED_DIR", processed)
    monkeypatch.setattr(document_service, "SUMMARIES_DIR", tmp_path)
    assert document_service.delete_document("doc-1") is True
    collection.delete.assert_called_once_with(ids=["doc-1_chunk_0"])
    assert list(originals.glob("*")) == []
    assert list(processed.glob("*")) == []


def test_delete_missing_document_returns_false(monkeypatch):
    monkeypatch.setattr(
        document_service, "document_collection", _fake_collection()
    )
    assert document_service.delete_document("nope") is False
