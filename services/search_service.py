
import re

# Import both collections from ChromaDB
from database.chroma_db import document_collection, memory_collection


# ------------------------------------------
# 1. SEARCH A SINGLE COLLECTION
# ------------------------------------------

def search_collection(
    collection,
    question,
    results_count=10,
    source_type="unknown",
    relevance_threshold=1.25,
    document_id=None
):
    # Check how many records are stored
    total_items = collection.count()

    if total_items == 0:
        return []

    # Do not request more results than available
    number_of_results = min(results_count, total_items)

    # Prepare search filters when a document ID is provided
    query_arguments = {
        "query_texts": [question],
        "n_results": number_of_results
    }

    # Restrict document searches to the selected PDF
    if document_id and source_type == "document":
        query_arguments["where"] = {
            "document_id": document_id
        }

    # Perform semantic search
    search_results = collection.query(**query_arguments)

    # Handle an empty search result
    if not search_results["documents"]:
        return []

    # Extract all required fields, including ChromaDB IDs
    ids = search_results["ids"][0]
    documents = search_results["documents"][0]
    metadatas = search_results["metadatas"][0]
    distances = search_results["distances"][0]

    filtered_results = []

    for index, document in enumerate(documents):

        distance = distances[index]

        # Ignore results outside the relevance threshold
        if distance > relevance_threshold:
            continue

        filtered_results.append({
            "id": ids[index],
            "document": document,
            "metadata": metadatas[index] or {},
            "distance": distance,
            "source_type": source_type
        })

    return filtered_results


# ------------------------------------------
# 2. SEARCH DOCUMENTS AND MEMORIES
# ------------------------------------------

def search_documents(
    question,
    results_count=10,
    document_id=None
):

    # Search uploaded PDFs, optionally restricting to one PDF
    document_results = search_collection(
        document_collection,
        question,
        results_count,
        "document",
        document_id=document_id
    )

    # Search personal memories only during unrestricted searches
    memory_results = []

    if not document_id:
        memory_results = search_collection(
            memory_collection,
            question,
            results_count,
            "memory"
        )

    # Combine the results
    all_results = document_results + memory_results

    # Sort by semantic distance
    all_results.sort(key=lambda result: result["distance"])

    unique_results = []
    seen_chunks = set()

    for result in all_results:

        document_text = result["document"]
        metadata = result["metadata"]
        source_type = result["source_type"]

        # Normalize content for duplicate detection
        normalized_text = " ".join(document_text.lower().split())

        if source_type == "document":

            file_name = metadata.get("file_name", "Unknown PDF")

            canonical_name = re.sub(
                r"^[0-9a-fA-F-]{36}_",
                "",
                file_name
            )

            page_number = metadata.get("page_number", "Unknown")

            unique_key = (
                source_type,
                canonical_name,
                page_number,
                normalized_text
            )

        else:

            unique_key = (
                source_type,
                normalized_text
            )

        # Skip duplicate chunks
        if unique_key in seen_chunks:
            continue

        seen_chunks.add(unique_key)
        unique_results.append(result)

    return unique_results[:results_count]
