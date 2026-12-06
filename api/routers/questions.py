
from fastapi import APIRouter, Depends

from api.dependencies import get_answer_service
from api.rate_limiter import question_rate_limiter
from api.schemas.question import QuestionRequest, QuestionResponse

router = APIRouter(prefix="/questions", tags=["Questions"])


@router.post("/ask", response_model=QuestionResponse)
def ask_question(
    request: QuestionRequest,
    answer_service=Depends(get_answer_service),
    _: None = Depends(question_rate_limiter),
):
    result = answer_service(request.question)

    return QuestionResponse(
        question=request.question,
        answer=result["answer"],
        sources=result["sources"],
    )
