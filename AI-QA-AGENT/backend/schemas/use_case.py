
from pydantic import BaseModel, ConfigDict
from typing import Optional


class UseCaseCreate(BaseModel):
    project_id: int
    title: str
    objective: Optional[str] = None
    primary_actor: Optional[str] = None
    preconditions: Optional[str] = None
    main_flow: Optional[str] = None
    alternative_flows: Optional[str] = None
    exceptions: Optional[str] = None
    postconditions: Optional[str] = None
    source_type: str
    source_excerpt: Optional[str] = None
    requirement_ids: list[int] = []

class UseCaseResponse(BaseModel):
    id: int
    project_id: int
    title: str
    objective: Optional[str] = None
    primary_actor: Optional[str] = None
    preconditions: Optional[str] = None
    main_flow: Optional[str] = None
    alternative_flows: Optional[str] = None
    exceptions: Optional[str] = None
    postconditions: Optional[str] = None
    source_type: str
    source_excerpt: Optional[str] = None
    status: str

    model_config = ConfigDict(from_attributes=True)
