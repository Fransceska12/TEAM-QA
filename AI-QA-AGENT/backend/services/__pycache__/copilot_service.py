

import json

from copilot import CopilotClient
from copilot.session_events import AssistantMessageData


async def generate_test_cases(
    requirement_title: str,
    requirement_description: str
):
    client = CopilotClient(
        working_directory="/home/userfransceska/AI-QA-AGENT"
    )

    prompt = f"""
Actúa como un ingeniero QA Senior especializado
en pruebas de software.

Analiza el siguiente requerimiento:

Título: {requirement_title}
Descripción: {requirement_description}

Genera casos de prueba en español que incluyan:
- Escenarios positivos.
- Escenarios negativos.
- Valores límite cuando estén especificados.
- Campos obligatorios.
- Otros escenarios relevantes.

Para cada caso incluye:
- title
- description
- test_type
- test_data
- steps
- expected_result

Reglas:
- No inventes reglas de negocio.
- Identifica información faltante.
- Evita casos duplicados.
- Utiliza criterios de calidad QA.
- No inventes límites que no estén especificados.
- Devuelve exclusivamente un JSON válido.
- No utilices bloques Markdown ni explicaciones fuera del JSON.

Formato obligatorio:

{{
  "test_cases": [
    {{
      "title": "Título del caso",
      "description": "Descripción",
      "test_type": "Positiva o Negativa",
      "test_data": "Datos utilizados",
      "steps": "1. Primer paso. 2. Segundo paso.",
      "expected_result": "Resultado esperado"
    }}
  ]
}}
"""

    started = False

    try:
        await client.start()
        started = True

        session = await client.create_session(
            model="auto"
        )

        response = await session.send_and_wait(
            prompt,
            timeout=120
        )

        if not response or not isinstance(
            response.data,
            AssistantMessageData
        ):
            raise RuntimeError(
                "Copilot no devolvió una respuesta válida."
            )

        content = response.data.content.strip()

        # Eliminar posibles bloques Markdown.
        if content.startswith("```"):
            content = content.replace("```json", "", 1)
            content = content.replace("```", "")
            content = content.strip()

        result = json.loads(content)

        if "test_cases" not in result:
            raise ValueError(
                "La respuesta no contiene test_cases."
            )

        cases = result["test_cases"]

        if not isinstance(cases, list) or not cases:
            raise ValueError(
                "Copilot no generó casos de prueba válidos."
            )

        required_fields = [
            "title",
            "description",
            "test_type",
            "expected_result"
        ]

        for case in cases:
            for field in required_fields:
                if not case.get(field):
                    raise ValueError(
                        f"Falta el campo obligatorio: {field}"
                    )

            case.setdefault("test_data", "")
            case.setdefault("steps", "")

        return cases

    finally:
        if started:
            await client.stop()


async def extract_requirements_from_document(
    document_text: str
):
    client = CopilotClient(
        working_directory="/home/userfransceska/AI-QA-AGENT"
    )

    prompt = f"""
Actúa como un analista de requisitos de software
y especialista QA Senior.

Analiza el siguiente documento y extrae los requisitos
funcionales y no funcionales que estén explícitamente
descritos.

DOCUMENTO:
{document_text}

Para cada requisito identifica:
- title
- description
- requirement_type (Funcional o No funcional)
- priority (Alta, Media o Baja)
- acceptance_criteria
- source_excerpt

Reglas:
- No inventes requisitos.
- No agregues funcionalidades que no estén en el documento.
- Evita requisitos duplicados.
- Conserva la trazabilidad con el contenido original.
- Si falta información, indícalo.
- Devuelve exclusivamente JSON válido.
- No uses bloques Markdown.

Formato obligatorio:

{{
  "requirements": [
    {{
      "title": "Título del requisito",
      "description": "Descripción",
      "requirement_type": "Funcional",
      "priority": "Alta",
      "acceptance_criteria": "Criterios de aceptación",
      "source_excerpt": "Fragmento original del documento"
    }}
  ]
}}
"""

    started = False

    try:
        await client.start()
        started = True

        session = await client.create_session(
            model="auto"
        )

        response = await session.send_and_wait(
            prompt,
            timeout=120
        )

        if not response or not isinstance(
            response.data,
            AssistantMessageData
        ):
            raise RuntimeError(
                "Copilot no devolvió una respuesta válida."
            )

        content = response.data.content.strip()

        if content.startswith("```"):
            content = content.replace("```json", "", 1)
            content = content.replace("```", "")
            content = content.strip()

        result = json.loads(content)

        if "requirements" not in result:
            raise ValueError(
                "La respuesta no contiene requirements."
            )

        requirements = result["requirements"]

        if not isinstance(requirements, list) or not requirements:
            raise ValueError(
                "Copilot no identificó requisitos válidos."
            )

        required_fields = [
            "title",
            "description",
            "requirement_type",
            "priority"
        ]

        for requirement in requirements:
            for field in required_fields:
                if not requirement.get(field):
                    raise ValueError(
                        f"Falta el campo obligatorio: {field}"
                    )

            requirement.setdefault("acceptance_criteria", "")
            requirement.setdefault("source_excerpt", "")

        return requirements

    finally:
        if started:
            await client.stop()



async def detect_semantic_duplicates(
    new_requirements: list,
    existing_requirements: list
):
    """
    Compara requisitos nuevos con los existentes y clasifica
    las coincidencias como duplicados, modificados o relacionados.
    """

    if not new_requirements or not existing_requirements:
        return []

    client = CopilotClient(
        working_directory="/home/userfransceska/AI-QA-AGENT"
    )

    prompt = f"""
Actúa como un experto Senior en Ingeniería de Requisitos
y aseguramiento de calidad de software.

Compara los requerimientos nuevos con los requerimientos
existentes de un proyecto.

REQUISITOS EXISTENTES:
{json.dumps(existing_requirements, ensure_ascii=False, indent=2)}

REQUISITOS NUEVOS:
{json.dumps(new_requirements, ensure_ascii=False, indent=2)}

Para cada requerimiento nuevo, identifica su coincidencia
más relevante entre los requerimientos existentes.

CLASIFICACIONES:

1. duplicate:
Ambos requisitos expresan esencialmente la misma necesidad,
objetivo y comportamiento.

2. modified:
Ambos tienen el mismo objetivo principal, pero el nuevo
requerimiento agrega, elimina o modifica condiciones,
reglas de negocio o funcionalidades importantes.

3. related:
Los requisitos pertenecen al mismo tema o módulo,
pero representan necesidades o funcionalidades diferentes.

NO confundas requisitos relacionados con duplicados.

Si no existe una coincidencia relevante, no incluyas
ese requerimiento en la lista de coincidencias.

Para cada coincidencia devuelve:
- new_index: posición del requisito nuevo, comenzando en 0.
- existing_id: ID del requisito existente.
- classification: duplicate, modified o related.
- similarity: porcentaje estimado entre 0 y 100.
- reason: explicación breve de la clasificación.

Devuelve exclusivamente JSON válido, sin Markdown.

Formato obligatorio:

{{
  "matches": [
    {{
      "new_index": 0,
      "existing_id": 12,
      "classification": "modified",
      "similarity": 95,
      "reason": "El nuevo requisito agrega teléfono y dirección."
    }}
  ]
}}

Si no existen coincidencias, devuelve:

{{
  "matches": []
}}

Devuelve como máximo una coincidencia por cada requerimiento nuevo:
la coincidencia más relevante.
"""

    started = False

    try:
        await client.start()
        started = True

        session = await client.create_session(
            model="auto"
        )

        response = await session.send_and_wait(
            prompt,
            timeout=120
        )

        if not response or not isinstance(
            response.data,
            AssistantMessageData
        ):
            raise RuntimeError(
                "Copilot no devolvió una respuesta válida."
            )

        content = response.data.content.strip()

        if content.startswith("```"):
            content = content.replace("```json", "", 1)
            content = content.replace("```", "")
            content = content.strip()

        result = json.loads(content)

        if "matches" not in result:
            raise ValueError(
                "La respuesta no contiene matches."
            )

        matches = result["matches"]

        if not isinstance(matches, list):
            raise ValueError(
                "El formato de coincidencias no es válido."
            )

        validated_matches = []

        valid_classifications = {
            "duplicate",
            "modified",
            "related"
        }

        for match in matches:
            new_index = match.get("new_index")
            existing_id = match.get("existing_id")
            classification = match.get("classification")
            similarity = match.get("similarity")

            if not isinstance(new_index, int):
                continue

            if not 0 <= new_index < len(new_requirements):
                continue

            if not isinstance(existing_id, int):
                continue

            if not any(
                item.get("id") == existing_id
                for item in existing_requirements
            ):
                continue

            if classification not in valid_classifications:
                continue

            if not isinstance(similarity, (int, float)):
                continue

            validated_matches.append({
                "new_index": new_index,
                "existing_id": existing_id,
                "classification": classification,
                "similarity": max(0, min(100, similarity)),
                "reason": str(match.get("reason", ""))
            })

        return validated_matches

    finally:
        if started:
            await client.stop()
