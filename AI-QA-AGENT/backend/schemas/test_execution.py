from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class TestExecutionCreate(BaseModel):
    test_case_id: int
    execution_status: str
    actual_result: Optional[str] = None
    observations: Optional[str] = None
    evidence: Optional[str] = None


class TestExecutionResponse(BaseModel):
    id: int
    test_case_id: int
    execution_status: str
    actual_result: Optional[str] = None
    observations: Optional[str] = None
    evidence: Optional[str] = None
    executed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)