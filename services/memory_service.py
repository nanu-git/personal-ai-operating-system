
import uuid
from datetime import datetime, timezone

# Reuse the existing ChromaDB personal memory collection.
from database.chroma_db import memory_collection


# ------------------------------------------
# 1. CONFIGURATION
# ------------------------------------------

# Supported memory types.
VALID_MEMORY_TYPES = {
    "personal",
    "project",
    "unclassified"
}

# Default relevance threshold for semantic search.
DEFAULT_RELEVANCE_THRESHOLD = 1.25

# Common project names mapped to their canonical project names.
PROJECT_ALIASES = {
    "sify": "SIFY Invoice Automation",
    "sify invoice automation": "SIFY Invoice Automation",

    "kdah": "KDAH Healthcare Claims TPA Automation",
    "tpa": "KDAH Healthcare Claims TPA Automation",
    "tpa document extractor": "KDAH Healthcare Claims TPA Automation",
    "kdah healthcare claims tpa automation":
        "KDAH Healthcare Claims TPA Automation",

    "personal ai operating system": "Personal AI Operating System",
}


# ------------------------------------------
# 2. COMMON UTILITIES
# ------------------------------------------

def get_current_time():
    # Generate a UTC timestamp for consistent tracking.
    return datetime.now(timezone.utc).isoformat()


def validate_text(value, field_name):
    # Ensure required text fields contain valid values.
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} cannot be empty.")

    return value.strip()



def build_memory_metadata(
    memory_type,
    category,
    source,
    created_at=None,
    updated_at=None,
    project_name=None,
    evidence_level="unverified"
):
    # Validate the memory type.
    memory_type = validate_text(memory_type, "Memory type").lower()

    if memory_type not in VALID_MEMORY_TYPES:
        raise ValueError(
            f"Invalid memory type. Choose from: {VALID_MEMORY_TYPES}"
        )

    # Supported evidence classifications.
    valid_evidence_levels = {
        "personal_contribution",
        "project_functionality",
        "planned",
        "unverified"
    }

    evidence_level = validate_text(
        evidence_level,
        "Evidence level"
    ).lower()

    if evidence_level not in valid_evidence_levels:
        raise ValueError(
            f"Invalid evidence level. Choose from: {valid_evidence_levels}"
        )

    # Validate the category and source.
    category = validate_text(category, "Category").lower()
    source = validate_text(source, "Source")

    # Generate timestamps when they are not provided.
    current_time = get_current_time()

    metadata = {
        "memory_type": memory_type,
        "category": category,
        "source": source,
        "evidence_level": evidence_level,
        "created_at": created_at or current_time,
        "updated_at": updated_at or current_time
    }

    # Add project information only when supplied.
    if project_name is not None:
        metadata["project_name"] = validate_text(
            project_name,
            "Project name"
        )

    return metadata



def build_search_filter(
    memory_type=None,
    category=None,
    project_name=None
):
    # Build ChromaDB metadata filters from supplied criteria.
    conditions = []

    # Add the memory type filter when provided.
    if memory_type is not None:
        memory_type = validate_text(
            memory_type, "Memory type"
        ).lower()

        if memory_type not in VALID_MEMORY_TYPES:
            raise ValueError("Invalid memory type.")

        conditions.append({
            "memory_type": memory_type
        })

    # Add the category filter when provided.
    if category is not None:
        conditions.append({
            "category": validate_text(
                category, "Category"
            ).lower()
        })

    # Add the project filter when provided.
    if project_name is not None:

        # Normalize the supplied project name using known aliases.
        requested_project = validate_text(
            project_name, "Project name"
        )

        canonical_project = PROJECT_ALIASES.get(
            requested_project.casefold(),
            requested_project
        )

        # Include legacy names so older memories remain searchable.
        project_names = [canonical_project]

        if canonical_project == "SIFY Invoice Automation":
            project_names.extend(["Sify", "SIFY", "sify"])

        elif canonical_project == "KDAH Healthcare Claims TPA Automation":
            project_names.extend([
                "KDAH",
                "TPA",
                "TPA Document Extractor"
            ])

        # Remove duplicates while preserving order.
        project_names = list(dict.fromkeys(project_names))

        # Use a direct filter for one name and OR for multiple names.
        if len(project_names) == 1:
            conditions.append({
                "project_name": project_names[0]
            })
        else:
            conditions.append({
                "$or": [
                    {"project_name": name}
                    for name in project_names
                ]
            })

    # No filters means search the entire collection.
    if not conditions:
        return None

    # ChromaDB uses a single condition directly.
    if len(conditions) == 1:
        return conditions[0]

    # Combine multiple conditions using logical AND.
    return {"$and": conditions}




def format_memory(memory_id, content, metadata, distance=None):
    # Provide a consistent response for every memory operation.
    metadata = metadata or {}

    result = {
        "memory_id": memory_id,
        "content": content,
        "memory_type": metadata.get(
            "memory_type", "unclassified"
        ),
        "category": metadata.get(
            "category", "uncategorized"
        ),
        "project_name": metadata.get("project_name"),
        "source": metadata.get(
            "source", "legacy_record"
        ),
        "evidence_level": metadata.get(
            "evidence_level", "unverified"
        ),
        "created_at": metadata.get("created_at"),
        "updated_at": metadata.get("updated_at")
    }

    # Include similarity distance only for search results.
    if distance is not None:
        result["distance"] = distance

    return result



# ------------------------------------------
# 3. SAVE MEMORY
# ------------------------------------------


def save_memory(
    content,
    category="general",
    source="user_input",
    memory_type="personal",
    project_name=None,
    evidence_level="unverified"
):
    """
    Save a personal or project memory in ChromaDB.
    """

    # Validate the memory content.
    content = validate_text(content, "Memory content")

    # Generate a unique memory identifier.
    memory_id = str(uuid.uuid4())

    # Prepare timestamps.
    current_time = get_current_time()

    # Prepare structured metadata.
    metadata = build_memory_metadata(
        memory_type=memory_type,
        category=category,
        source=source,
        created_at=current_time,
        updated_at=current_time,
        project_name=project_name,
        evidence_level=evidence_level
    )

    # Save the memory in the existing collection.
    memory_collection.add(
        ids=[memory_id],
        documents=[content],
        metadatas=[metadata]
    )

    return {
        "memory_id": memory_id,
        "content": content,
        "metadata": metadata
    }



# ------------------------------------------
# 4. SEARCH MEMORIES
# ------------------------------------------

def search_memories(
    query,
    results_count=5,
    category=None,
    relevance_threshold=DEFAULT_RELEVANCE_THRESHOLD,
    memory_type=None,
    project_name=None
):
    """
    Search memories using semantic similarity.

    Supports filtering by memory type, category and project.
    """

    # Validate the search query.
    query = validate_text(query, "Search query")

    # Validate result count.
    results_count = int(results_count)

    if results_count < 1:
        raise ValueError("Results count must be at least 1.")

    # Validate relevance threshold.
    relevance_threshold = float(relevance_threshold)

    if relevance_threshold < 0:
        raise ValueError("Relevance threshold cannot be negative.")

    # Check whether memories exist.
    total_memories = memory_collection.count()

    if total_memories == 0:
        return []

    # Build metadata filters.
    where_filter = build_search_filter(
        memory_type=memory_type,
        category=category,
        project_name=project_name
    )

    # Prepare semantic search arguments.
    query_arguments = {
        "query_texts": [query],
        "n_results": min(results_count, total_memories),
        "include": [
            "documents",
            "metadatas",
            "distances"
        ]
    }

    if where_filter:
        query_arguments["where"] = where_filter

    # Search ChromaDB.
    search_results = memory_collection.query(**query_arguments)

    # Extract results.
    ids = search_results["ids"][0]
    documents = search_results["documents"][0]
    metadatas = search_results["metadatas"][0]
    distances = search_results["distances"][0]

    memories = []

    for index, memory_id in enumerate(ids):

        # Exclude results outside the relevance threshold.
        distance = distances[index]

        if distance > relevance_threshold:
            continue

        # Format the retrieved memory.
        memories.append(
            format_memory(
                memory_id=memory_id,
                content=documents[index],
                metadata=metadatas[index],
                distance=distance
            )
        )

    return memories


# ------------------------------------------
# 5. GET ONE MEMORY
# ------------------------------------------

def get_memory(memory_id):
    """
    Retrieve one memory using its unique ID.
    """

    memory_id = validate_text(memory_id, "Memory ID")

    result = memory_collection.get(
        ids=[memory_id],
        include=["documents", "metadatas"]
    )

    if not result["ids"]:
        return None

    return format_memory(
        memory_id=result["ids"][0],
        content=result["documents"][0],
        metadata=result["metadatas"][0]
    )


# ------------------------------------------
# 6. UPDATE MEMORY
# ------------------------------------------


def update_memory(
    memory_id,
    content=None,
    category=None,
    memory_type=None,
    project_name=None,
    evidence_level=None
):
    """
    Update an existing memory without changing its ID.
    """

    # Retrieve the existing memory.
    existing_memory = get_memory(memory_id)

    if existing_memory is None:
        return False

    # Preserve existing content unless new content is provided.
    updated_content = existing_memory["content"]

    if content is not None:
        updated_content = validate_text(
            content, "Updated memory content"
        )

    # Preserve existing metadata unless changes are supplied.
    updated_type = (
        memory_type
        if memory_type is not None
        else existing_memory["memory_type"]
    )

    updated_category = (
        category
        if category is not None
        else existing_memory["category"]
    )

    updated_project = (
        project_name
        if project_name is not None
        else existing_memory["project_name"]
    )

    updated_evidence = (
        evidence_level
        if evidence_level is not None
        else existing_memory["evidence_level"]
    )

    # Retrieve the original metadata.
    current_record = memory_collection.get(
        ids=[memory_id],
        include=["metadatas"]
    )

    original_metadata = current_record["metadatas"][0] or {}

    # Rebuild metadata while preserving the original source and creation date.
    metadata = build_memory_metadata(
        memory_type=updated_type,
        category=updated_category,
        source=original_metadata.get(
            "source", "legacy_record"
        ),
        created_at=original_metadata.get("created_at"),
        updated_at=get_current_time(),
        project_name=updated_project,
        evidence_level=updated_evidence
    )

    # Update the existing record without changing its ID.
    memory_collection.update(
        ids=[memory_id],
        documents=[updated_content],
        metadatas=[metadata]
    )

    return True



# ------------------------------------------
# 7. DELETE MEMORY
# ------------------------------------------

def delete_memory(memory_id):
    """
    Delete one memory using its unique ID.
    """

    # Verify that the memory exists.
    existing_memory = get_memory(memory_id)

    if existing_memory is None:
        return False

    # Delete only the requested memory.
    memory_collection.delete(
        ids=[memory_id]
    )

    return True
