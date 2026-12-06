
from fastapi import APIRouter, Depends

from api.dependencies import get_answer_service
from api.schemas.question import QuestionRequest, QuestionResponse

router = APIRouter(prefix="/questions", tags=["Questions"])


@router.post("/ask", response_model=QuestionResponse)
def ask_question(
    request: QuestionRequest,
    answer_service=Depends(get_answer_service),
):
    result = answer_service(request.question)

    return QuestionResponse(
        question=request.question,
        answer=result["answer"],
        sources=result["sources"],
    )
