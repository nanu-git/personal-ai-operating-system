from pydantic import BaseModel


class MemoryRequest(BaseModel):
    content: str
    category: str = "general"
    memory_type: str = "personal"
    project_name: str | None = None
    evidence_level: str = "unverified"


class MemoryUpdateRequest(BaseModel):
    content: str | None = None
    category: str | None = None
    memory_type: str | None = None
    project_name: str | None = None
    evidence_level: str | None = None
