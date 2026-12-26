
from pydantic import BaseModel, Field, field_validator


class QuestionRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Question to ask the personal AI assistant",
    )

    conversation_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Existing conversation ID",
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty.")

        return value

    @field_validator("conversation_id")
    @classmethod
    def validate_conversation_id(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError("Conversation ID cannot be empty.")

        return value


class QuestionResponse(BaseModel):
    conversation_id: str
    question: str
    answer: str
    sources: list[dict]
