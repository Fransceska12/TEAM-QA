from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.database.models import Requirement, Scenario, TestCase, UseCase


def get_project_test_cases(db: Session, project_id: int) -> list[TestCase]:
    return (
        db.query(TestCase)
        .outerjoin(
            Requirement,
            TestCase.requirement_id == Requirement.id,
        )
        .outerjoin(
            Scenario,
            TestCase.scenario_id == Scenario.id,
        )
        .outerjoin(
            UseCase,
            Scenario.use_case_id == UseCase.id,
        )
        .filter(
            or_(
                Requirement.project_id == project_id,
                UseCase.project_id == project_id,
            )
        )
        .order_by(TestCase.id.desc())
        .all()
    )
