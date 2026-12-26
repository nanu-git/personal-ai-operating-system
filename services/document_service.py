import hashlib
import json
import os
import shutil
import uuid

from core.config import settings
from database.chroma_db import document_collection
from services.chunking_services import create_chunks
from services.pdf_service import extract_text_from_pdf

ORIGINAL_FILES_DIR = settings.original_files_dir
PROCESSED_DIR = settings.processed_dir
SUMMARIES_DIR = settings.summaries_dir


def compute_file_hash(file_path):
    """SHA-256 of the file contents, used for duplicate detection."""
    digest = hashlib.sha256()
    with open(file_path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def find_document_by_hash(file_hash):
    """Return existing document info for this hash, or None."""
    result = document_collection.get(
        where={"file_hash": file_hash}, include=["metadatas"])
    metadatas = [m for m in (result.get("metadatas") or []) if m]
    if not metadatas:
        return None
    first = metadatas[0]
    return {
        "document_id": first.get("document_id"),
        "file_name": first.get("file_name", "Unknown"),
        "document_type": "pdf",
        "original_path": first.get("original_path", ""),
        "pages": [],
        "page_count": len({m.get("page_number") for m in metadatas}),
        "chunk_count": len(metadatas),
        "duplicate": True,
    }


def list_documents():
    """List uploaded documents with page/chunk counts."""
    result = document_collection.get(include=["metadatas"])
    documents = {}
    for metadata in result.get("metadatas") or []:
        if not metadata or not metadata.get("document_id"):
            continue
        doc = documents.setdefault(metadata["document_id"], {
            "document_id": metadata["document_id"],
            "file_name": metadata.get("file_name", "Unknown"),
            "pages": set(),
            "chunk_count": 0,
        })
        doc["chunk_count"] += 1
        if metadata.get("page_number") is not None:
            doc["pages"].add(str(metadata["page_number"]))
    listing = [{
        "document_id": d["document_id"],
        "file_name": d["file_name"],
        "page_count": len(d["pages"]),
        "chunk_count": d["chunk_count"],
    } for d in documents.values()]
    listing.sort(key=lambda item: item["file_name"].lower())
    return listing


def delete_document(document_id):
    """Delete a document's chunks and stored files. False if unknown."""
    if not document_id or "/" in str(document_id) or "\\" in str(document_id):
        raise ValueError("Invalid document_id.")
    result = document_collection.get(
        where={"document_id": document_id}, include=["metadatas"])
    ids = result.get("ids") or []
    if not ids:
        return False
    document_collection.delete(ids=ids)
    for folder in (ORIGINAL_FILES_DIR, PROCESSED_DIR, SUMMARIES_DIR):
        if folder.exists():
            for path in folder.glob(f"{document_id}*"):
                if path.is_file():
                    path.unlink()
    return True


def process_document(file_path):
    """Ingest a PDF: dedupe by hash, reject empty text, store chunks."""
    file_hash = compute_file_hash(file_path)
    existing = find_document_by_hash(file_hash)
    if existing:
        return existing

    document_id = str(uuid.uuid4())
    file_name = os.path.basename(file_path)
    ORIGINAL_FILES_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    saved_pdf_path = ORIGINAL_FILES_DIR / f"{document_id}_{file_name}"
    shutil.copy2(file_path, saved_pdf_path)

    pages = extract_text_from_pdf(str(saved_pdf_path))
    chunks = []
    if pages:
        chunks = create_chunks(
            pages,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap,
        )
    if not chunks:
        # Empty/unreadable PDF: do not leave an orphan copy behind.
        saved_pdf_path.unlink(missing_ok=True)
        return None

    chunk_ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
    chunk_metadata = [{
        "document_id": document_id,
        "file_name": file_name,
        "file_hash": file_hash,
        "original_path": str(saved_pdf_path),
        "page_number": chunk["page_number"],
        "chunk_index": index,
        "document_type": "pdf",
    } for index, chunk in enumerate(chunks)]
    document_collection.add(
        ids=chunk_ids,
        documents=[chunk["text"] for chunk in chunks],
        metadatas=chunk_metadata,
    )

    document_data = {
        "document_id": document_id,
        "file_name": file_name,
        "document_type": "pdf",
        "original_path": str(saved_pdf_path),
        "pages": pages,
        "page_count": len(pages),
        "chunk_count": len(chunks),
        "duplicate": False,
    }
    with open(PROCESSED_DIR / f"{document_id}.json", "w",
              encoding="utf-8") as json_file:
        json.dump(document_data, json_file, ensure_ascii=False, indent=4)
    return document_data
