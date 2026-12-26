import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from api.security import require_api_key
from services.orchestrator_service import handle_request

router = APIRouter(tags=["Chat"], dependencies=[Depends(require_api_key)])


class ChatRequest(BaseModel):
    message: str
    conversation_id: str = "default"


@router.post("/chat")
async def chat(request: ChatRequest):
    message = request.message.strip()
    if not message:
        raise HTTPException(400, "Message cannot be empty.")
    try:
        result = await handle_request(
            message, conversation_id=request.conversation_id)
    except Exception as error:
        raise HTTPException(502, f"Chat failed: {error}") from error
    try:
        result["result"] = json.loads(result["result"])
    except (ValueError, TypeError, KeyError):
        pass
    return result
