
import uuid

from fastapi import APIRouter, Depends

from api.dependencies import (
    get_answer_service,
    get_conversation_manager,
)
from api.rate_limiter import question_rate_limiter
from api.schemas.question import QuestionRequest, QuestionResponse
from api.security import require_api_key

router = APIRouter(prefix="/questions", tags=["Questions"],
                   dependencies=[Depends(require_api_key)])


@router.post("/ask", response_model=QuestionResponse)
def ask_question(
    request: QuestionRequest,
    answer_service=Depends(get_answer_service),
    conversation_manager=Depends(get_conversation_manager),
    _: None = Depends(question_rate_limiter),
):
    conversation_id = request.conversation_id or str(uuid.uuid4())

    conversation_history = conversation_manager.get_history(
        conversation_id
    )

    result = answer_service(
        request.question,
        conversation_history=conversation_history,
    )

    answer = result["answer"]
    sources = result["sources"]

    # Persist both messages only after answer generation succeeds.
    conversation_manager.add_message(
        conversation_id,
        "user",
        request.question,
    )

    conversation_manager.add_message(
        conversation_id,
        "assistant",
        answer,
    )

    return QuestionResponse(
        conversation_id=conversation_id,
        question=request.question,
        answer=answer,
        sources=sources,
    )
