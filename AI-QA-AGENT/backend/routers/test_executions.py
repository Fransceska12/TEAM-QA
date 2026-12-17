
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import TestCase, TestExecution
from backend.schemas.test_execution import (
    TestExecutionCreate,
    TestExecutionResponse
)

router = APIRouter(
    prefix="/test-executions",
    tags=["Test Executions"]
)


@router.post("/", response_model=TestExecutionResponse)
def create_test_execution(
    execution: TestExecutionCreate,
    db: Session = Depends(get_db)
):
    test_case = db.query(TestCase).filter(
        TestCase.id == execution.test_case_id
    ).first()

    if test_case is None:
        raise HTTPException(
            status_code=404,
            detail="Caso de prueba no encontrado"
        )

    if test_case.status != "approved":
        raise HTTPException(
            status_code=400,
            detail="Solo se pueden ejecutar casos de prueba aprobados"
        )

    if execution.execution_status not in [
        "passed", "failed", "blocked"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Estado inválido. Usa passed, failed o blocked"
        )

    new_execution = TestExecution(
        test_case_id=execution.test_case_id,
        execution_status=execution.execution_status,
        actual_result=execution.actual_result,
        observations=execution.observations,
        evidence=execution.evidence
    )

    db.add(new_execution)
    db.commit()
    db.refresh(new_execution)

    return new_execution


@router.get(
    "/test-case/{test_case_id}",
    response_model=list[TestExecutionResponse]
)
def list_test_executions(
    test_case_id: int,
    db: Session = Depends(get_db)
):
    test_case = db.query(TestCase).filter(
        TestCase.id == test_case_id
    ).first()

    if test_case is None:
        raise HTTPException(
            status_code=404,
            detail="Caso de prueba no encontrado"
        )

    return db.query(TestExecution).filter(
        TestExecution.test_case_id == test_case_id
    ).order_by(TestExecution.id.desc()).all()
