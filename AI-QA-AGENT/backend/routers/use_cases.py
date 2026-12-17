
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import Project, Requirement, UseCase
from backend.schemas.use_case import UseCaseCreate, UseCaseResponse

router = APIRouter(
    prefix="/use-cases",
    tags=["Use Cases"]
)


@router.post("/", response_model=UseCaseResponse)
def create_use_case(
    use_case: UseCaseCreate,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == use_case.project_id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Proyecto no encontrado"
        )

    requirements = []

    if use_case.requirement_ids:
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(use_case.requirement_ids),
            Requirement.project_id == use_case.project_id
        ).all()

        if len(requirements) != len(set(use_case.requirement_ids)):
            raise HTTPException(
                status_code=400,
                detail="Uno o más requerimientos no existen o pertenecen a otro proyecto"
            )

    new_use_case = UseCase(
        project_id=use_case.project_id,
        title=use_case.title,
        objective=use_case.objective,
        primary_actor=use_case.primary_actor,
        preconditions=use_case.preconditions,
        main_flow=use_case.main_flow,
        alternative_flows=use_case.alternative_flows,
        exceptions=use_case.exceptions,
        postconditions=use_case.postconditions,
        source_type=use_case.source_type,
        source_excerpt=use_case.source_excerpt,
        requirements=requirements
    )

    db.add(new_use_case)
    db.commit()
    db.refresh(new_use_case)

    return new_use_case


@router.get(
    "/project/{project_id}",
    response_model=list[UseCaseResponse]
)
def list_use_cases(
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

    return db.query(UseCase).filter(
        UseCase.project_id == project_id
    ).order_by(UseCase.id.desc()).all()


@router.post("/{use_case_id}/approve")
def approve_use_case(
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

    if use_case.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Este caso de uso ya fue revisado"
        )

    use_case.status = "approved"
    db.commit()

    return {
        "message": "Caso de uso aprobado correctamente",
        "use_case_id": use_case.id,
        "status": use_case.status
    }


@router.post("/{use_case_id}/reject")
def reject_use_case(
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

    if use_case.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Este caso de uso ya fue revisado"
        )

    use_case.status = "rejected"
    db.commit()

    return {
        "message": "Caso de uso rechazado correctamente",
        "use_case_id": use_case.id,
        "status": use_case.status
    }
