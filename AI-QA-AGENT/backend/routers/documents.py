import re
import unicodedata
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, Depends
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import (
    Project,
    Requirement,
    RequirementVersion,
    Scenario,
    UseCase,
)
from backend.services.document_service import extract_text_from_document
from backend.services.copilot_service import (
    analyze_document_for_ingestion,
    detect_semantic_duplicates,
)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".md"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def normalize_text(value):
    """Normaliza texto para comparar títulos y contenido de requisitos."""
    if not value:
        return ""

    value = str(value).strip().lower()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def get_content_signature(description, acceptance_criteria, source_excerpt):
    """Genera una firma normalizada del contenido de un requisito."""
    signature = (
        normalize_text(description),
        normalize_text(acceptance_criteria),
        normalize_text(source_excerpt),
    )

    if not any(signature):
        return None

    return signature


@router.post("/analyze")
async def analyze_document(
    project_id: int = Form(...),
    file: UploadFile = File(...),
    manual_file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    extension = Path(file.filename or "").suffix.lower()
    manual_extension = (
        Path(manual_file.filename or "").suffix.lower()
        if manual_file
        else None
    )

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Formato no permitido. Utiliza PDF, DOCX, XLSX o MD.",
        )
    if manual_file and manual_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Formato de manual no permitido. Utiliza PDF, DOCX, XLSX o MD.",
        )

    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Proyecto no encontrado.",
        )

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="El archivo supera el límite de 10 MB.",
            )

        if not content:
            raise HTTPException(
                status_code=400,
                detail="El archivo está vacío.",
            )

        extracted_text = extract_text_from_document(
            file_content=content,
            filename=file.filename,
        )

        if not extracted_text or not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No se pudo extraer texto del documento.",
            )

        manual_text = None
        if manual_file:
            manual_content = await manual_file.read(MAX_FILE_SIZE + 1)
            if len(manual_content) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail="El manual supera el límite de 10 MB.",
                )
            if not manual_content:
                raise HTTPException(
                    status_code=400,
                    detail="El manual está vacío.",
                )

            manual_text = extract_text_from_document(
                file_content=manual_content,
                filename=manual_file.filename or "",
            )
            if not manual_text or not manual_text.strip():
                raise HTTPException(
                    status_code=422,
                    detail="No se pudo extraer texto del manual.",
                )

        analysis = await analyze_document_for_ingestion(
            document_text=extracted_text,
            manual_text=manual_text,
        )
        assessment = analysis["assessment"]

        if assessment["requires_manual"] and manual_text is None:
            return {
                "document_type": "manual_required",
                "needs_manual": True,
                "project_id": project_id,
                "project_name": project.name,
                "filename": file.filename,
                "message": (
                    "El documento no contiene suficiente detalle operativo. "
                    "Adjunta el manual de usuario para continuar."
                ),
                "manual_request_reason": assessment.get("reason", ""),
                "information_gaps": assessment["information_gaps"],
            }

        generated_requirements = analysis["requirements"]
        extracted_use_cases = analysis["use_cases"]

        # 3. Consultar los requisitos existentes del proyecto.
        existing_requirements = (
            db.query(Requirement)
            .filter(Requirement.project_id == project_id)
            .all()
        )

        # 3.1 Preparar los requisitos existentes para la IA.
        existing_requirements_data = [
            {
                "id": requirement.id,
                "title": requirement.title,
                "description": requirement.description or "",
                "acceptance_criteria": requirement.acceptance_criteria or "",
            }
            for requirement in existing_requirements
        ]

        # 3.2 Comparar requisitos nuevos con los existentes mediante IA.
        matches = await detect_semantic_duplicates(
            new_requirements=generated_requirements,
            existing_requirements=existing_requirements_data,
        )

        matches_by_index = {
            match["new_index"]: match
            for match in matches
            if isinstance(match.get("new_index"), int)
            and 0 <= match["new_index"] < len(generated_requirements)
        }
        existing_by_id = {
            requirement.id: requirement
            for requirement in existing_requirements
        }
        requirements_by_title = {
            normalize_text(requirement.title): requirement
            for requirement in existing_requirements
        }
        requirements_by_signature = {}
        for requirement in existing_requirements:
            signature = get_content_signature(
                requirement.description,
                requirement.acceptance_criteria,
                requirement.source_excerpt,
            )
            if signature:
                requirements_by_signature[signature] = requirement
        requirements_by_key = {}

        possible_duplicates = []
        proposed_changes = []
        related_indexes = set()

        for match in matches:
            new_index = match.get("new_index")
            existing_id = match.get("existing_id")
            classification = match.get("classification")

            if not isinstance(new_index, int) or not (0 <= new_index < len(generated_requirements)):
                continue

            new_requirement = generated_requirements[new_index]
            existing_requirement = existing_by_id.get(existing_id)
            if existing_requirement is None:
                continue

            if classification == "duplicate":
                requirements_by_key[new_requirement["key"]] = existing_requirement
                possible_duplicates.append({
                    "new_requirement": {
                        "title": new_requirement.get("title", ""),
                        "description": new_requirement.get("description", ""),
                    },
                    "existing_requirement": {
                        "id": existing_requirement.id,
                        "title": existing_requirement.title,
                        "description": existing_requirement.description or "",
                    },
                    "similarity": match.get("similarity"),
                    "reason": match.get("reason", ""),
                    "classification": "duplicate",
                })

            elif classification == "modified":
                requirements_by_key[new_requirement["key"]] = existing_requirement
                proposed_changes.append({
                    "new_requirement": {
                        "title": new_requirement.get("title", ""),
                        "description": new_requirement.get("description", ""),
                        "priority": new_requirement.get("priority", "Media"),
                        "requirement_type": new_requirement.get("requirement_type"),
                        "acceptance_criteria": new_requirement.get("acceptance_criteria", ""),
                        "source_excerpt": new_requirement.get("source_excerpt", ""),
                    },
                    "existing_requirement": {
                        "id": existing_requirement.id,
                        "title": existing_requirement.title,
                        "description": existing_requirement.description or "",
                        "priority": existing_requirement.priority,
                        "requirement_type": existing_requirement.requirement_type,
                        "acceptance_criteria": existing_requirement.acceptance_criteria or "",
                        "source_excerpt": existing_requirement.source_excerpt or "",
                    },
                    "similarity": match.get("similarity"),
                    "reason": match.get("reason", ""),
                    "status": "pending",
                })

            elif classification == "related":
                related_indexes.add(new_index)

        # 4. Guardar requisitos nuevos y evitar duplicados exactos.
        saved_requirements = []
        skipped_requirements = 0
        duplicates_by_title = 0
        duplicates_by_content = 0

        existing_titles = {
            normalize_text(requirement.title)
            for requirement in existing_requirements
        }
        existing_content_signatures = set()

        for requirement in existing_requirements:
            signature = get_content_signature(
                requirement.description,
                requirement.acceptance_criteria,
                requirement.source_excerpt,
            )
            if signature:
                existing_content_signatures.add(signature)

        for index, item in enumerate(generated_requirements):
            if not isinstance(item, dict) or not item.get("title"):
                skipped_requirements += 1
                continue

            match = matches_by_index.get(index)

            # No guardar automáticamente duplicados ni modificaciones.
            if match and match.get("classification") in {"duplicate", "modified"}:
                skipped_requirements += 1
                if match.get("classification") == "duplicate":
                    duplicates_by_content += 1
                continue

           
            normalized_title = normalize_text(item.get("title"))

            content_signature = get_content_signature(
                item.get("description", ""),
                item.get("acceptance_criteria", ""),
                item.get("source_excerpt", "")
            )

            # Comprobar si existe un requisito con el mismo título.
            
            if normalized_title in existing_titles:
                matching_requirement = requirements_by_title.get(normalized_title)

                skipped_requirements += 1

                if matching_requirement:
                    requirements_by_key[item["key"]] = matching_requirement
                    already_reported = any(
                        duplicate["existing_requirement"]["id"]
                        == matching_requirement.id
                        for duplicate in possible_duplicates
                    )

                    already_proposed = any(
                        change["existing_requirement"]["id"]
                        == matching_requirement.id
                        for change in proposed_changes
                    )

                    # La IA ya determinó si es duplicado o modificación.
                    # No debemos decidirlo comparando textos literalmente.
                    if not already_reported and not already_proposed:
                        matching = matches_by_index.get(index)

                        if matching and matching.get("classification") == "duplicate":
                            possible_duplicates.append({
                                "new_requirement": {
                                    "title": item.get("title", ""),
                                    "description": item.get("description", "")
                                },
                                "existing_requirement": {
                                    "id": matching_requirement.id,
                                    "title": matching_requirement.title,
                                    "description": matching_requirement.description or ""
                                },
                                "similarity": matching.get("similarity"),
                                "classification": "duplicate",
                                "reason": matching.get("reason", "Misma necesidad funcional.")
                            })

                        elif matching and matching.get("classification") == "modified":
                            proposed_changes.append({
                                "new_requirement": {
                                    "title": item.get("title", ""),
                                    "description": item.get("description", ""),
                                    "priority": item.get("priority", "Media"),
                                    "requirement_type": item.get("requirement_type"),
                                    "acceptance_criteria": item.get("acceptance_criteria", ""),
                                    "source_excerpt": item.get("source_excerpt", "")
                                },
                                "existing_requirement": {
                                    "id": matching_requirement.id,
                                    "title": matching_requirement.title,
                                    "description": matching_requirement.description or "",
                                    "priority": matching_requirement.priority,
                                    "requirement_type": matching_requirement.requirement_type,
                                    "acceptance_criteria": matching_requirement.acceptance_criteria or "",
                                    "source_excerpt": matching_requirement.source_excerpt or ""
                                },
                                "similarity": matching.get("similarity"),
                                "reason": matching.get("reason", "Se identificaron cambios funcionales."),
                                "status": "pending"
                            })

                continue


            # Comprobar duplicados por contenido.
            if (
                content_signature
                and content_signature in existing_content_signatures
            ):
                skipped_requirements += 1
                duplicates_by_content += 1
                matching_requirement = requirements_by_signature.get(
                    content_signature
                )
                if matching_requirement:
                    requirements_by_key[item["key"]] = matching_requirement
                continue


            requirement = Requirement(
                project_id=project_id,
                title=item["title"],
                description=item.get("description", ""),
                priority=item.get("priority", "Media"),
                requirement_type=item.get("requirement_type"),
                source_type=item["source_type"],
                acceptance_criteria=item.get("acceptance_criteria", ""),
                source_excerpt=item.get("source_excerpt", ""),
            )
            db.add(requirement)
            db.flush()
            saved_requirements.append(requirement)
            requirements_by_key[item["key"]] = requirement
            existing_titles.add(normalized_title)
            requirements_by_title[normalized_title] = requirement
            if content_signature:
                existing_content_signatures.add(content_signature)
                requirements_by_signature[content_signature] = requirement
                # 5. Guardar las modificaciones propuestas para revisión de QA.
        for change in proposed_changes:
            old = change["existing_requirement"]
            new = change["new_requirement"]

            # Evitar registrar dos veces la misma propuesta pendiente.
            existing_proposal = (
                db.query(RequirementVersion)
                .filter(
                    RequirementVersion.requirement_id == old["id"],
                    RequirementVersion.new_title == new["title"],
                    RequirementVersion.new_description == new["description"],
                    RequirementVersion.status == "pending",
                )
                .first()
            )

            if existing_proposal:
                continue

        # 5. Guardar las modificaciones propuestas para revisión de QA.
        for change in proposed_changes:
            old = change["existing_requirement"]
            new = change["new_requirement"]

            existing_proposal = (
                db.query(RequirementVersion)
                .filter(
                    RequirementVersion.requirement_id == old["id"],
                    RequirementVersion.new_title == new["title"],
                    RequirementVersion.new_description == new["description"],
                    RequirementVersion.status == "pending",
                )
                .first()
            )

            if existing_proposal:
                change["version_id"] = existing_proposal.id
                continue

            version = RequirementVersion(
                requirement_id=old["id"],
                old_title=old["title"],
                old_description=old["description"],
                old_priority=old.get("priority"),
                old_requirement_type=old.get("requirement_type"),
                old_acceptance_criteria=old.get("acceptance_criteria"),
                new_title=new["title"],
                new_description=new["description"],
                new_priority=new.get("priority"),
                new_requirement_type=new.get("requirement_type"),
                new_acceptance_criteria=new.get("acceptance_criteria"),
                status="pending",
            )

            db.add(version)
            db.flush()

            # Enviar el ID al frontend.
            change["version_id"] = version.id

        existing_use_cases = (
            db.query(UseCase)
            .filter(UseCase.project_id == project_id)
            .all()
        )
        use_cases_by_title = {
            normalize_text(use_case.title): use_case
            for use_case in existing_use_cases
        }
        saved_use_cases = []
        processed_use_cases = []
        saved_scenarios = []
        skipped_use_cases = 0

        for item in extracted_use_cases:
            normalized_title = normalize_text(item["title"])
            use_case = use_cases_by_title.get(normalized_title)
            if use_case is None:
                use_case = UseCase(
                    project_id=project_id,
                    title=item["title"],
                    objective=item["objective"],
                    primary_actor=item["primary_actor"],
                    preconditions=item["preconditions"],
                    main_flow=item["main_flow"],
                    alternative_flows=item["alternative_flows"],
                    exceptions=item["exceptions"],
                    postconditions=item["postconditions"],
                    source_type=item["source_type"],
                    source_excerpt=item["source_excerpt"],
                    status="pending",
                )
                db.add(use_case)
                db.flush()
                saved_use_cases.append(use_case)
                use_cases_by_title[normalized_title] = use_case
            else:
                skipped_use_cases += 1
            processed_use_cases.append(use_case)

            for requirement_key in item["requirement_keys"]:
                requirement = requirements_by_key.get(requirement_key)
                if requirement and requirement not in use_case.requirements:
                    use_case.requirements.append(requirement)

            existing_scenario_titles = {
                normalize_text(scenario.title)
                for scenario in db.query(Scenario)
                .filter(Scenario.use_case_id == use_case.id)
                .all()
            }
            for scenario_data in item["scenarios"]:
                normalized_scenario_title = normalize_text(scenario_data["title"])
                if normalized_scenario_title in existing_scenario_titles:
                    continue
                scenario = Scenario(
                    use_case_id=use_case.id,
                    title=scenario_data["title"],
                    description=scenario_data["description"],
                    scenario_type=scenario_data["scenario_type"],
                    expected_result=scenario_data["expected_result"],
                    priority=scenario_data["priority"],
                    status="pending",
                )
                db.add(scenario)
                saved_scenarios.append(scenario)
                existing_scenario_titles.add(normalized_scenario_title)

        db.commit()

        for requirement in saved_requirements:
            db.refresh(requirement)
        for use_case in saved_use_cases:
            db.refresh(use_case)
        for scenario in saved_scenarios:
            db.refresh(scenario)

        extracted_requirements_only = (
            any(item["source_type"] == "extracted" for item in generated_requirements)
            and any(item["source_type"] == "generated" for item in extracted_use_cases)
        )
        use_cases_only = (
            any(item["source_type"] == "inferred" for item in generated_requirements)
            and any(item["source_type"] == "extracted" for item in extracted_use_cases)
        )
        if use_cases_only:
            analysis_mode = "use_cases_only"
        elif extracted_requirements_only:
            analysis_mode = "requirements_only"
        elif (
            any(item["source_type"] == "extracted" for item in generated_requirements)
            and any(item["source_type"] == "extracted" for item in extracted_use_cases)
        ):
            analysis_mode = "requirements_and_use_cases"
        else:
            analysis_mode = "manual_enriched" if manual_text else "derived"

        disclaimer = assessment.get("disclaimer", "")
        if manual_text and assessment["quality"] == "insufficient" and not disclaimer:
            disclaimer = (
                "El manual de usuario también es incompleto. Los requisitos, "
                "casos de uso y escenarios generados pueden tener vacíos o "
                "desviaciones; QA debe revisarlos antes de aprobarlos o ejecutarlos."
            )

        return {
            "message": "Documento analizado; los artefactos quedan pendientes de revisión QA.",
            "filename": file.filename,
            "project_id": project_id,
            "project_name": project.name,
            "file_type": extension,
            "characters_extracted": len(extracted_text),
            "manual_provided": manual_text is not None,
            "analysis_mode": analysis_mode,
            "assessment": {
                **assessment,
                "disclaimer": disclaimer,
            },
            "total_requirements_detected": len(generated_requirements),
            "total_requirements_saved": len(saved_requirements),
            "total_requirements_skipped": skipped_requirements,
            "total_semantic_duplicates": len(possible_duplicates),
            "possible_duplicates": possible_duplicates,
            "proposed_changes": proposed_changes,
            "total_proposed_changes": len(proposed_changes),
            "duplicates_by_title": duplicates_by_title,
            "duplicates_by_content": duplicates_by_content,
            "total_use_cases_detected": len(extracted_use_cases),
            "total_use_cases_saved": len(saved_use_cases),
            "total_use_cases_skipped": skipped_use_cases,
            "total_scenarios_saved": len(saved_scenarios),
            "use_cases": [
                {
                    "id": item.id,
                    "project_id": item.project_id,
                    "title": item.title,
                    "objective": item.objective,
                    "primary_actor": item.primary_actor,
                    "source_type": item.source_type,
                    "status": item.status,
                    "requirement_ids": [
                        requirement.id for requirement in item.requirements
                    ],
                    "scenarios": [
                        {
                            "id": scenario.id,
                            "title": scenario.title,
                            "scenario_type": scenario.scenario_type,
                            "expected_result": scenario.expected_result,
                            "status": scenario.status,
                        }
                        for scenario in item.scenarios
                    ],
                }
                for item in processed_use_cases
            ],
            "requirements": [
                {
                    "id": item.id,
                    "project_id": item.project_id,
                    "title": item.title,
                    "description": item.description,
                    "priority": item.priority,
                    "requirement_type": item.requirement_type,
                    "acceptance_criteria": item.acceptance_criteria,
                    "source_excerpt": item.source_excerpt,
                    "source_type": item.source_type,
                }
                for item in saved_requirements
            ],
        }

    except HTTPException:
        db.rollback()
        raise

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error processing document: {str(error)}",
        )

    finally:
        await file.close()
        if manual_file:
            await manual_file.close()
