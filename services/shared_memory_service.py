
from core.config import settings
# Common memory interface used by all specialized agents.

# Reuse the existing memory and knowledge services.
from services.memory_service import delete_memory as delete_memory_service
from services.memory_service import get_memory as get_memory_service
from services.memory_service import save_memory as save_memory_service
from services.memory_service import search_memories as search_memories_service
from services.memory_service import update_memory as update_memory_service
from services.search_service import search_documents

# ------------------------------------------
# 1. SEARCH ALL KNOWLEDGE
# ------------------------------------------

def search_knowledge(query, results_count=10, document_id=None):
    """Search uploaded documents and stored memories."""

    return search_documents(
        question=query,
        results_count=results_count,
        document_id=document_id
    )


# ------------------------------------------
# 2. SEARCH MEMORIES
# ------------------------------------------

def search_memory(
    query,
    results_count=5,
    memory_type=None,
    category=None,
    project_name=None,
    relevance_threshold=settings.relevance_threshold
):
    """Search memories using semantic similarity and metadata filters."""

    return search_memories_service(
        query=query,
        results_count=results_count,
        memory_type=memory_type,
        category=category,
        project_name=project_name,
        relevance_threshold=relevance_threshold
    )


# ------------------------------------------
# 3. SEARCH PERSONAL MEMORIES
# ------------------------------------------

def search_personal_memories(query, results_count=5, category=None):
    """Search only personal memories."""

    return search_memory(
        query=query,
        results_count=results_count,
        memory_type="personal",
        category=category
    )


# ------------------------------------------
# 4. SEARCH PROJECT MEMORIES
# ------------------------------------------

def search_project_memories(
    query,
    project_name,
    results_count=5,
    category=None
):
    """Search memories belonging to a particular project."""

    return search_memory(
        query=query,
        results_count=results_count,
        memory_type="project",
        category=category,
        project_name=project_name
    )


# ------------------------------------------
# 5. SAVE MEMORY
# ------------------------------------------

def save_shared_memory(
    content,
    memory_type="personal",
    category="general",
    source="agent",
    project_name=None
):
    """Save a memory through the common interface."""

    return save_memory_service(
        content=content,
        memory_type=memory_type,
        category=category,
        source=source,
        project_name=project_name
    )


# ------------------------------------------
# 6. GET MEMORY
# ------------------------------------------

def get_shared_memory(memory_id):
    """Retrieve one memory by its unique ID."""

    return get_memory_service(memory_id)


# ------------------------------------------
# 7. UPDATE MEMORY
# ------------------------------------------

def update_shared_memory(
    memory_id,
    content=None,
    memory_type=None,
    category=None,
    project_name=None
):
    """Update an existing memory."""

    return update_memory_service(
        memory_id=memory_id,
        content=content,
        memory_type=memory_type,
        category=category,
        project_name=project_name
    )


# ------------------------------------------
# 8. DELETE MEMORY
# ------------------------------------------

def delete_shared_memory(memory_id):
    """Delete one memory."""

    return delete_memory_service(memory_id)
