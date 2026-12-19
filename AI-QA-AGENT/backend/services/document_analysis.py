VALID_REQUIREMENT_SOURCES = {"extracted", "inferred"}
VALID_USE_CASE_SOURCES = {"extracted", "generated", "complemented"}
VALID_SCENARIO_TYPES = {
    "positive",
    "negative",
    "alternative",
    "exception",
    "boundary",
}


def validate_document_analysis(result, manual_provided=False):
    if not isinstance(result, dict):
        raise ValueError("El análisis documental debe ser un objeto JSON.")

    assessment = result.get("assessment")
    if not isinstance(assessment, dict):
        raise ValueError("El análisis no contiene assessment.")

    quality = assessment.get("quality")
    if quality not in {"sufficient", "insufficient"}:
        raise ValueError("assessment.quality debe ser sufficient o insufficient.")

    requires_manual = assessment.get("requires_manual")
    if not isinstance(requires_manual, bool):
        raise ValueError("assessment.requires_manual debe ser booleano.")

    gaps = assessment.get("information_gaps", [])
    if not isinstance(gaps, list) or not all(
        isinstance(gap, str) for gap in gaps
    ):
        raise ValueError("assessment.information_gaps debe ser una lista de texto.")

    requirements = result.get("requirements")
    use_cases = result.get("use_cases")
    if not isinstance(requirements, list) or not isinstance(use_cases, list):
        raise ValueError("requirements y use_cases deben ser listas.")

    if (requires_manual or quality == "insufficient") and not manual_provided:
        return {
            "assessment": {
                **assessment,
                "requires_manual": True,
                "information_gaps": gaps,
            },
            "requirements": [],
            "use_cases": [],
        }

    requirement_keys = set()
    normalized_requirements = []
    for index, item in enumerate(requirements, start=1):
        if not isinstance(item, dict):
            raise ValueError("Se encontró un requisito inválido.")

        key = item.get("key")
        title = item.get("title")
        description = item.get("description")
        source_type = item.get("source_type")
        if not all(isinstance(value, str) and value.strip() for value in (
            key,
            title,
            description,
        )):
            raise ValueError(f"El requisito {index} carece de key, título o descripción.")
        if key in requirement_keys:
            raise ValueError(f"Clave de requisito duplicada: {key}.")
        if source_type not in VALID_REQUIREMENT_SOURCES:
            raise ValueError(
                f"Origen de requisito no permitido para {key}: {source_type}."
            )

        requirement_keys.add(key)
        normalized_requirements.append({
            **item,
            "key": key.strip(),
            "title": title.strip(),
            "description": description.strip(),
            "source_type": source_type,
            "priority": item.get("priority") or "medium",
            "requirement_type": item.get("requirement_type") or "Funcional",
            "acceptance_criteria": item.get("acceptance_criteria") or "",
            "source_excerpt": item.get("source_excerpt") or "",
        })

    use_case_keys = set()
    normalized_use_cases = []
    for index, item in enumerate(use_cases, start=1):
        if not isinstance(item, dict):
            raise ValueError("Se encontró un caso de uso inválido.")

        key = item.get("key")
        title = item.get("title")
        source_type = item.get("source_type")
        requirement_refs = item.get("requirement_keys", [])
        scenarios = item.get("scenarios", [])

        if not all(isinstance(value, str) and value.strip() for value in (key, title)):
            raise ValueError(f"El caso de uso {index} carece de key o título.")
        if key in use_case_keys:
            raise ValueError(f"Clave de caso de uso duplicada: {key}.")
        if source_type not in VALID_USE_CASE_SOURCES:
            raise ValueError(
                f"Origen de caso de uso no permitido para {key}: {source_type}."
            )
        if not isinstance(requirement_refs, list) or not all(
            isinstance(reference, str) and reference in requirement_keys
            for reference in requirement_refs
        ):
            raise ValueError(
                f"El caso de uso {key} referencia requisitos desconocidos."
            )
        if normalized_requirements and not requirement_refs:
            raise ValueError(
                f"El caso de uso {key} debe vincularse con al menos un requisito."
            )
        if not isinstance(scenarios, list):
            raise ValueError(f"Los escenarios del caso de uso {key} deben ser una lista.")
        if (
            scenarios == []
            and quality == "sufficient"
            and not manual_provided
        ):
            raise ValueError(
                f"El caso de uso {key} no contiene escenarios de prueba."
            )

        normalized_scenarios = []
        for scenario_index, scenario in enumerate(scenarios, start=1):
            if not isinstance(scenario, dict):
                raise ValueError(f"Escenario {scenario_index} de {key} inválido.")
            if not all(
                isinstance(scenario.get(field), str)
                and scenario[field].strip()
                for field in ("title", "description", "expected_result")
            ):
                raise ValueError(
                    f"Escenario {scenario_index} de {key} carece de datos obligatorios."
                )
            scenario_type = scenario.get("scenario_type")
            if scenario_type not in VALID_SCENARIO_TYPES:
                raise ValueError(
                    f"Tipo de escenario no permitido para {key}: {scenario_type}."
                )
            normalized_scenarios.append({
                **scenario,
                "title": scenario["title"].strip(),
                "description": scenario["description"].strip(),
                "expected_result": scenario["expected_result"].strip(),
                "priority": scenario.get("priority") or "medium",
            })

        use_case_keys.add(key)
        normalized_use_cases.append({
            **item,
            "key": key.strip(),
            "title": title.strip(),
            "source_type": source_type,
            "requirement_keys": requirement_refs,
            "scenarios": normalized_scenarios,
            "objective": item.get("objective") or "",
            "primary_actor": item.get("primary_actor") or "",
            "preconditions": item.get("preconditions") or "",
            "main_flow": item.get("main_flow") or "",
            "alternative_flows": item.get("alternative_flows") or "",
            "exceptions": item.get("exceptions") or "",
            "postconditions": item.get("postconditions") or "",
            "source_excerpt": item.get("source_excerpt") or "",
        })

    if not normalized_requirements and not normalized_use_cases:
        if manual_provided:
            assessment["quality"] = "insufficient"
            assessment["information_gaps"] = gaps or [
                "No se pudo identificar una funcionalidad verificable."
            ]
        else:
            raise ValueError(
                "La IA no identificó requisitos ni casos de uso accionables."
            )

    return {
        "assessment": {
            **assessment,
            "requires_manual": False if manual_provided else requires_manual,
            "information_gaps": gaps,
        },
        "requirements": normalized_requirements,
        "use_cases": normalized_use_cases,
    }
