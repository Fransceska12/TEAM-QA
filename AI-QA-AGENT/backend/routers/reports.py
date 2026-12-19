from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import Project, TestCase, TestExecution
from backend.services.project_test_cases import get_project_test_cases


router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


def build_report(db: Session, test_cases: list[TestCase], project_name: str | None):
    test_case_ids = [test_case.id for test_case in test_cases]
    executions = (
        db.query(TestExecution)
        .filter(TestExecution.test_case_id.in_(test_case_ids))
        .order_by(TestExecution.id.asc())
        .all()
        if test_case_ids
        else []
    )

    latest_by_case = {}
    for execution in executions:
        latest_by_case[execution.test_case_id] = execution

    latest_statuses = [
        execution.execution_status
        for execution in latest_by_case.values()
    ]

    return {
        "project_name": project_name,
        "test_cases": {
            "total": len(test_cases),
            "pending_validation": sum(
                test_case.status == "pending"
                for test_case in test_cases
            ),
            "approved": sum(
                test_case.status == "approved"
                for test_case in test_cases
            ),
            "rejected": sum(
                test_case.status == "rejected"
                for test_case in test_cases
            ),
        },
        "executions": {
            "records": len(executions),
            "cases_executed": len(latest_by_case),
            "approved_cases_not_executed": sum(
                test_case.status == "approved"
                and test_case.id not in latest_by_case
                for test_case in test_cases
            ),
            "latest_passed": latest_statuses.count("passed"),
            "latest_failed": latest_statuses.count("failed"),
            "latest_blocked": latest_statuses.count("blocked"),
        },
        "note": (
            "Estos datos reflejan resultados registrados manualmente; "
            "no representan cobertura automatizada."
        ),
    }


@router.get("/project/{project_id}")
def get_project_report(
    project_id: int,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Proyecto no encontrado"
        )

    return build_report(
        db,
        get_project_test_cases(db, project_id),
        project.name,
    )


@router.get("/overview")
def get_overview_report(db: Session = Depends(get_db)):
    test_cases = db.query(TestCase).order_by(TestCase.id.desc()).all()
    return build_report(db, test_cases, None)
