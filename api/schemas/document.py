
from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    message: str
    document_id: str
    file_name: str
    page_count: int = Field(ge=0)
    chunk_count: int = Field(ge=0)
    duplicate: bool = False
