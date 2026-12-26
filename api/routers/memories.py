from fastapi import APIRouter, Depends, HTTPException, Query

from api.schemas.memory import MemoryRequest, MemoryUpdateRequest
from api.security import require_api_key
from services.conversation_service import conversation_manager
from services.memory_service import (
    delete_memory,
    get_memory,
    save_memory,
    search_memories,
    update_memory,
)

router = APIRouter(tags=["Memories"],
                   dependencies=[Depends(require_api_key)])


@router.post("/memories")
def create_memory(request: MemoryRequest):
    try:
        return save_memory(
            content=request.content, category=request.category,
            source="api", memory_type=request.memory_type,
            project_name=request.project_name,
            evidence_level=request.evidence_level)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get("/memories/search")
def search_memory_endpoint(q: str, results_count: int = 5):
    try:
        return {"query": q,
                "results": search_memories(q, results_count=results_count)}
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get("/memories/{memory_id}")
def read_memory(memory_id: str):
    memory = get_memory(memory_id)
    if memory is None:
        raise HTTPException(404, "Memory not found.")
    return memory


@router.put("/memories/{memory_id}")
def edit_memory(memory_id: str, request: MemoryUpdateRequest):
    try:
        updated = update_memory(
            memory_id, content=request.content, category=request.category,
            memory_type=request.memory_type,
            project_name=request.project_name,
            evidence_level=request.evidence_level)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    if not updated:
        raise HTTPException(404, "Memory not found.")
    return get_memory(memory_id)


@router.delete("/memories/{memory_id}")
def remove_memory(memory_id: str, confirm: bool = Query(default=False)):
    if not confirm:
        raise HTTPException(
            400, "Pass ?confirm=true to delete this memory.")
    if not delete_memory(memory_id):
        raise HTTPException(404, "Memory not found.")
    return {"success": True, "memory_id": memory_id}


@router.get("/conversations")
def get_conversations(limit: int = 20):
    return {"conversations": conversation_manager.list_conversations(limit)}


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):
    conversation = conversation_manager.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(404, "Conversation not found.")
    return conversation
