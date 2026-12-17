
from pydantic import BaseModel, ConfigDict
from typing import Optional


class ScenarioCreate(BaseModel):
    use_case_id: int
    title: str
    description: Optional[str] = None
    scenario_type: str
    expected_result: Optional[str] = None
    priority: Optional[str] = "medium"


class ScenarioResponse(BaseModel):
    id: int
    use_case_id: int
    title: str
    description: Optional[str] = None
    scenario_type: str
    expected_result: Optional[str] = None
    priority: str
    status: str

    model_config = ConfigDict(from_attributes=True)
