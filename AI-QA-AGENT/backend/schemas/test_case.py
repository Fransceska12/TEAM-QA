from pydantic import BaseModel, ConfigDict
from typing import Optional


class TestCaseCreate(BaseModel):
    requirement_id: Optional[int] = None
    scenario_id: Optional[int] = None
    title: str
    description: str
    test_type: str
    expected_result: str
    test_data: Optional[str] = None
    steps: Optional[str] = None
    status: Optional[str] = "pending"


class TestCaseUpdate(BaseModel):
    title: str
    description: str
    test_type: str
    expected_result: str
    test_data: Optional[str] = None
    steps: Optional[str] = None


class TestCaseResponse(BaseModel):
    id: int
    requirement_id: Optional[int] = None
    scenario_id: Optional[int] = None
    title: str
    description: str
    test_type: str
    expected_result: str
    test_data: Optional[str] = None
    steps: Optional[str] = None
    status: str

    model_config = ConfigDict(from_attributes=True)