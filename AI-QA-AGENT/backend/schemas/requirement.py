
from pydantic import BaseModel, ConfigDict
from typing import Optional


class RequirementCreate(BaseModel):
    project_id: int
    title: str
    description: str
    priority: Optional[str] = "medium"
    requirement_type: Optional[str] = None
    source_type: Optional[str] = "manual"
    acceptance_criteria: Optional[str] = None
    source_excerpt: Optional[str] = None


class RequirementResponse(BaseModel):
    id: int
    project_id: int
    title: str
    description: str
    priority: str
    requirement_type: Optional[str] = None
    source_type: Optional[str] = "unknown"
    acceptance_criteria: Optional[str] = None
    source_excerpt: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
