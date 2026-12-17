
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import UseCase, Scenario
from backend.schemas.scenario import ScenarioCreate, ScenarioResponse
from backend.services.copilot_service import generate_scenarios_from_use_case

router = APIRouter(
    prefix="/scenarios",
    tags=["Scenarios"]
)


@router.post("/", response_model=ScenarioResponse)
def create_scenario(
    scenario: ScenarioCreate,
    db: Session = Depends(get_db)
):
    use_case = db.query(UseCase).filter(
        UseCase.id == scenario.use_case_id
    ).first()

    if use_case is None:
        raise HTTPException(
            status_code=404,
            detail="Caso de uso no encontrado"
        )

    new_scenario = Scenario(
        use_case_id=scenario.use_case_id,
        title=scenario.title,
        description=scenario.description,
        scenario_type=scenario.scenario_type,
        expected_result=scenario.expected_result,
        priority=scenario.priority
    )

    db.add(new_scenario)
    db.commit()
    db.refresh(new_scenario)

    return new_scenario


@router.get(
    "/use-case/{use_case_id}",
    response_model=list[ScenarioResponse]
)
def list_scenarios(
    use_case_id: int,
    db: Session = Depends(get_db)
):
    use_case = db.query(UseCase).filter(
        UseCase.id == use_case_id
    ).first()

    if use_case is None:
        raise HTTPException(
            status_code=404,
            detail="Caso de uso no encontrado"
        )

    return db.query(Scenario).filter(
        Scenario.use_case_id == use_case_id
    ).order_by(Scenario.id.desc()).all()


@router.post("/{scenario_id}/approve")
def approve_scenario(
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

    if scenario.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Este escenario ya fue revisado"
        )

    scenario.status = "approved"
    db.commit()

    return {
        "message": "Escenario aprobado correctamente",
        "scenario_id": scenario.id,
        "status": scenario.status
    }


@router.post("/{scenario_id}/reject")
def reject_scenario(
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

    if scenario.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Este escenario ya fue revisado"
        )

    scenario.status = "rejected"
    db.commit()

    return {
        "message": "Escenario rechazado correctamente",
        "scenario_id": scenario.id,
        "status": scenario.status
    }

@router.post("/generate/{use_case_id}")
async def generate_scenarios(
    use_case_id: int,
    db: Session = Depends(get_db)
):
    use_case = db.query(UseCase).filter(
        UseCase.id == use_case_id
    ).first()

    if use_case is None:
        raise HTTPException(
            status_code=404,
            detail="Caso de uso no encontrado"
        )

    if use_case.status != "approved":
        raise HTTPException(
            status_code=400,
            detail="Solo se pueden generar escenarios para casos de uso aprobados"
        )

    use_case_data = {
        "title": use_case.title,
        "objective": use_case.objective,
        "primary_actor": use_case.primary_actor,
        "preconditions": use_case.preconditions,
        "main_flow": use_case.main_flow,
        "alternative_flows": use_case.alternative_flows,
        "exceptions": use_case.exceptions,
        "postconditions": use_case.postconditions,
        "source_excerpt": use_case.source_excerpt
    }

    try:
        generated_scenarios = await generate_scenarios_from_use_case(
            use_case_data
        )

        existing_titles = {
            scenario.title.strip().lower()
            for scenario in db.query(Scenario).filter(
                Scenario.use_case_id == use_case_id
            ).all()
        }

        saved_scenarios = []

        for item in generated_scenarios:
            normalized_title = item["title"].strip().lower()

            if normalized_title in existing_titles:
                continue

            new_scenario = Scenario(
                use_case_id=use_case_id,
                title=item["title"],
                description=item["description"],
                scenario_type=item["scenario_type"],
                expected_result=item["expected_result"],
                priority=item.get("priority", "medium"),
                status="pending"
            )

            db.add(new_scenario)
            existing_titles.add(normalized_title)
            saved_scenarios.append(new_scenario)

        db.commit()

        for scenario in saved_scenarios:
            db.refresh(scenario)

        return {
            "message": "Generación de escenarios completada",
            "use_case_id": use_case_id,
            "total_generated": len(generated_scenarios),
            "total_saved": len(saved_scenarios),
            "total_skipped": len(generated_scenarios) - len(saved_scenarios),
            "scenarios": [
                {
                    "id": scenario.id,
                    "title": scenario.title,
                    "description": scenario.description,
                    "scenario_type": scenario.scenario_type,
                    "expected_result": scenario.expected_result,
                    "priority": scenario.priority,
                    "status": scenario.status
                }
                for scenario in saved_scenarios
            ]
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error al generar escenarios: {str(e)}"
        )