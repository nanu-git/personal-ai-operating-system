from unittest.mock import MagicMock

from services.chunking_services import create_chunks
from services.search_service import keyword_score, search_collection


def test_chunking_keeps_sentences_together():
    pages = [{
        "page_number": 1,
        "text": (
            "First sentence here. Second one follows. "
            "Third sentence ends."
        ),
    }]
    result = create_chunks(pages, chunk_size=6, overlap=3)
    assert result == [
        {
            "text": "First sentence here. Second one follows.",
            "page_number": 1,
        },
        {
            "text": "Second one follows. Third sentence ends.",
            "page_number": 1,
        },
    ]


def test_keyword_score_counts_exact_terms():
    assert keyword_score(
        "waiting period for refractive error",
        "The waiting period is 24 months.",
    ) == 0.5


def test_hybrid_search_rescues_exact_term_match():
    collection = MagicMock()
    collection.count.return_value = 1
    collection.query.return_value = {
        "ids": [["chunk-1"]],
        "documents": [["Refractive error waiting period is 24 months."]],
        "metadatas": [[{"document_id": "doc-1", "page_number": 3}]],
        # Beyond the default 1.25 threshold, within the rescue range.
        "distances": [[1.6]],
    }
    results = search_collection(
        collection=collection,
        question="refractive error waiting period",
        source_type="document",
    )
    assert len(results) == 1
    assert results[0]["keyword_score"] == 1.0
    assert results[0]["score"] < results[0]["distance"]
