
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from backend.database.db import get_db
from backend.database.models import (
    Project,
    Requirement,
    RequirementVersion,
)
from backend.schemas.requirement import (
    RequirementCreate,
    RequirementResponse
)

router = APIRouter(
    prefix="/requirements",
    tags=["Requirements"]
)


@router.post("/", response_model=RequirementResponse)
def create_requirement(
    requirement: RequirementCreate,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == requirement.project_id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Proyecto no encontrado"
        )

    new_requirement = Requirement(
    project_id=requirement.project_id,
    title=requirement.title,
    description=requirement.description,
    priority=requirement.priority,
    requirement_type=requirement.requirement_type,
    source_type=requirement.source_type or "manual",
    acceptance_criteria=requirement.acceptance_criteria,
    source_excerpt=requirement.source_excerpt
)

    db.add(new_requirement)
    db.commit()
    db.refresh(new_requirement)

    return new_requirement

@router.get(
    "/project/{project_id}",
    response_model=list[RequirementResponse]
)
def list_requirements(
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

    return db.query(Requirement).filter(
        Requirement.project_id == project_id
    ).order_by(Requirement.id.desc()).all()

@router.post("/versions/{version_id}/approve")
def approve_requirement_version(
    version_id: int,
    db: Session = Depends(get_db)
):
    version = db.query(RequirementVersion).filter(
        RequirementVersion.id == version_id
    ).first()

    if version is None:
        raise HTTPException(
            status_code=404,
            detail="Propuesta de modificación no encontrada"
        )

    if version.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Esta propuesta ya fue revisada"
        )

    requirement = db.query(Requirement).filter(
        Requirement.id == version.requirement_id
    ).first()

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail="Requerimiento original no encontrado"
        )

    try:
        # Aplicar la nueva versión aprobada.
        requirement.title = version.new_title
        requirement.description = version.new_description
        requirement.priority = version.new_priority
        requirement.requirement_type = version.new_requirement_type
        requirement.acceptance_criteria = version.new_acceptance_criteria

        # Registrar la decisión de QA.
        version.status = "approved"
        version.review_date = datetime.now(timezone.utc)

        db.commit()

        return {
            "message": "Modificación aprobada correctamente",
            "version_id": version.id,
            "requirement_id": requirement.id,
            "status": version.status
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Error al aprobar la modificación"
        )

@router.post("/versions/{version_id}/reject")
def reject_requirement_version(
    version_id: int,
    db: Session = Depends(get_db)
):
    version = db.query(RequirementVersion).filter(
        RequirementVersion.id == version_id
    ).first()

    if version is None:
        raise HTTPException(
            status_code=404,
            detail="Propuesta de modificación no encontrada"
        )

    if version.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Esta propuesta ya fue revisada"
        )

    try:
        # Registrar el rechazo de QA.
        version.status = "rejected"
        version.review_date = datetime.now(timezone.utc)

        # El requerimiento original permanece sin cambios.
        db.commit()

        return {
            "message": "Modificación rechazada correctamente",
            "version_id": version.id,
            "requirement_id": version.requirement_id,
            "status": version.status
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Error al rechazar la modificación"
        )