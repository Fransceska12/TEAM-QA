

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import Project, Requirement, TestCase, Scenario
from backend.schemas.test_case import (
    TestCaseCreate,
    TestCaseUpdate,
    TestCaseResponse
)
from backend.services.project_test_cases import get_project_test_cases

from backend.services.copilot_service import (
    generate_test_cases,
    generate_test_cases_from_scenario
)

router = APIRouter(
    prefix="/test-cases",
    tags=["Test Cases"]
)


@router.post("/", response_model=TestCaseResponse)
def create_test_case(
    test_case: TestCaseCreate,
    db: Session = Depends(get_db)
):
    requirement = db.query(Requirement).filter(
        Requirement.id == test_case.requirement_id
    ).first()

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found"
        )

    new_test_case = TestCase(
        requirement_id=test_case.requirement_id,
        title=test_case.title,
        description=test_case.description,
        test_type=test_case.test_type,
        expected_result=test_case.expected_result,
        test_data=test_case.test_data,
        steps=test_case.steps,
        status=test_case.status
    )

    db.add(new_test_case)
    db.commit()
    db.refresh(new_test_case)

    return new_test_case


@router.get(
    "/requirement/{requirement_id}",
    response_model=list[TestCaseResponse]
)
def list_test_cases(
    requirement_id: int,
    db: Session = Depends(get_db)
):
    requirement = db.query(Requirement).filter(
        Requirement.id == requirement_id
    ).first()

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found"
        )

    return db.query(TestCase).filter(
        TestCase.requirement_id == requirement_id
    ).order_by(TestCase.id.desc()).all()


@router.get(
    "/project/{project_id}",
    response_model=list[TestCaseResponse]
)
def list_project_test_cases(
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

    return get_project_test_cases(db, project_id)



@router.post("/generate/{requirement_id}")
async def generate_cases(
    requirement_id: int,
    db: Session = Depends(get_db)
):
    requirement = db.query(Requirement).filter(
        Requirement.id == requirement_id
    ).first()

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found"
        )

    try:
        generated_cases = await generate_test_cases(
            requirement_title=requirement.title,
            requirement_description=requirement.description
        )

        saved_cases = []
        skipped_cases = 0

        for case in generated_cases:
            normalized_title = " ".join(
                case["title"].strip().lower().split()
            )

            existing_cases = db.query(TestCase).filter(
                TestCase.requirement_id == requirement_id
            ).all()

            duplicate = any(
                " ".join(
                    existing.title.strip().lower().split()
                ) == normalized_title
                for existing in existing_cases
            )

            if duplicate:
                skipped_cases += 1
                continue

            new_case = TestCase(
                requirement_id=requirement_id,
                title=case["title"].strip(),
                description=case["description"],
                test_type=case["test_type"],
                test_data=case.get("test_data", ""),
                steps=case.get("steps", ""),
                expected_result=case["expected_result"],
                status="pending"
            )

            db.add(new_case)
            saved_cases.append(new_case)

        db.commit()

        for case in saved_cases:
            db.refresh(case)

        return {
            "message": "Test cases processed successfully",
            "total_generated": len(generated_cases),
            "total_saved": len(saved_cases),
            "total_skipped": skipped_cases,
            "test_cases": saved_cases
        }

    except Exception as error:
        db.rollback()

        raise HTTPException(
            status_code=502,
            detail=f"Error generating test cases with Copilot: {str(error)}"
        )

@router.post("/generate-from-scenario/{scenario_id}")
async def generate_cases_from_scenario(
    scenario_id: int,
    db: Session = Depends(get_db)
):
    scenario = db.query(Scenario).filter(
        Scenario.id == scenario_id
    ).first()

    if scenario is None:
        raise HTTPException(
            status_code=404,
            detail="Escenario no encontrado"
        )

    if scenario.status != "approved":
        raise HTTPException(
            status_code=400,
            detail="Solo se pueden generar casos de prueba desde escenarios aprobados"
        )

    scenario_data = {
        "title": scenario.title,
        "description": scenario.description,
        "scenario_type": scenario.scenario_type,
        "expected_result": scenario.expected_result,
        "priority": scenario.priority
    }

    try:
        generated_cases = await generate_test_cases_from_scenario(
            scenario_data
        )

        existing_titles = {
            " ".join(case.title.strip().lower().split())
            for case in db.query(TestCase).filter(
                TestCase.scenario_id == scenario_id
            ).all()
        }

        saved_cases = []

        for case in generated_cases:
            normalized_title = " ".join(
                case["title"].strip().lower().split()
            )

            if normalized_title in existing_titles:
                continue

            new_case = TestCase(
                requirement_id=None,
                scenario_id=scenario_id,
                title=case["title"].strip(),
                description=case["description"],
                test_type=case["test_type"],
                test_data=case.get("test_data", ""),
                steps=case.get("steps", ""),
                expected_result=case["expected_result"],
                status="pending"
            )

            db.add(new_case)
            existing_titles.add(normalized_title)
            saved_cases.append(new_case)

        db.commit()

        for case in saved_cases:
            db.refresh(case)

        return {
            "message": "Casos de prueba generados correctamente",
            "scenario_id": scenario_id,
            "total_generated": len(generated_cases),
            "total_saved": len(saved_cases),
            "total_skipped": len(generated_cases) - len(saved_cases),
            "test_cases": [
                {
                    "id": case.id,
                    "title": case.title,
                    "description": case.description,
                    "test_type": case.test_type,
                    "test_data": case.test_data,
                    "steps": case.steps,
                    "expected_result": case.expected_result,
                    "status": case.status
                }
                for case in saved_cases
            ]
        }

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail=f"Error al generar casos de prueba: {str(error)}"
        )

@router.post("/{test_case_id}/approve")
def approve_test_case(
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

    if test_case.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Este caso de prueba ya fue revisado"
        )

    test_case.status = "approved"
    db.commit()

    return {
        "message": "Caso de prueba aprobado correctamente",
        "test_case_id": test_case.id,
        "status": test_case.status
    }


@router.post("/{test_case_id}/reject")
def reject_test_case(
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

    if test_case.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Este caso de prueba ya fue revisado"
        )

    test_case.status = "rejected"
    db.commit()

    return {
        "message": "Caso de prueba rechazado correctamente",
        "test_case_id": test_case.id,
        "status": test_case.status
    }


@router.put("/{test_case_id}", response_model=TestCaseResponse)
def update_test_case(
    test_case_id: int,
    update: TestCaseUpdate,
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

    if test_case.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Solo se pueden editar casos pendientes de validación"
        )

    values = update.model_dump()
    for field in ("title", "description", "test_type", "expected_result"):
        values[field] = values[field].strip()
        if not values[field]:
            raise HTTPException(
                status_code=422,
                detail=f"El campo {field} no puede estar vacío"
            )

    for field, value in values.items():
        setattr(test_case, field, value)

    db.commit()
    db.refresh(test_case)
    return test_case


@router.get("/scenario/{scenario_id}", response_model=list[TestCaseResponse])
def list_test_cases_by_scenario(
    scenario_id: int,
    db: Session = Depends(get_db)
):
    scenario = db.query(Scenario).filter(
        Scenario.id == scenario_id
    ).first()

    if scenario is None:
        raise HTTPException(
            status_code=404,
            detail="Escenario no encontrado"
        )

    return db.query(TestCase).filter(
        TestCase.scenario_id == scenario_id
    ).all()