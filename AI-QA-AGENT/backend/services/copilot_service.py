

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




async def detect_semantic_duplicates(new_requirements, existing_requirements):
    if not new_requirements or not existing_requirements:
        return []

    client = CopilotClient(
        working_directory="/home/userfransceska/AI-QA-AGENT"
    )

    prompt = f"""
Actúa como un especialista Senior en análisis de requisitos
de software y control de calidad QA.

Compara cada requisito nuevo con los requisitos existentes.

Tu objetivo es identificar si representan:
1. duplicate: la misma necesidad y el mismo comportamiento.
2. modified: la misma necesidad, pero con cambios reales de comportamiento.
3. related: necesidades diferentes, aunque estén relacionadas temáticamente.

REQUISITOS NUEVOS:
{json.dumps(new_requirements, ensure_ascii=False)}

REQUISITOS EXISTENTES:
{json.dumps(existing_requirements, ensure_ascii=False)}

REGLAS IMPORTANTES PARA CLASIFICAR:

A. DUPLICATE:
Clasifica como duplicate cuando ambos requisitos expresen
la misma necesidad, acción, reglas y resultado esperado.

No consideres una modificación:
- Cambiar palabras por sinónimos.
- Cambiar el orden de las palabras.
- Mejorar la redacción.
- Agregar expresiones como "el sistema debe".
- Cambiar "permitir registrar" por "permitir ingresar".
- Reformular una oración sin cambiar su significado.

Ejemplo:
"El sistema debe permitir registrar un cliente con nombre,
documento de identidad y correo electrónico."

"El sistema debe permitir registrar un cliente ingresando
nombre, documento de identidad y correo electrónico."

Resultado: duplicate.

B. MODIFIED:
Clasifica como modified solamente cuando se identifique
un cambio real en la necesidad o comportamiento.

Comprueba específicamente:
- Reglas de negocio.
- Validaciones.
- Campos obligatorios.
- Condiciones y restricciones.
- Actores y permisos.
- Resultados esperados.
- Criterios de aceptación.

Ejemplo:
Original: "El sistema debe permitir registrar clientes."

Nuevo: "El sistema debe permitir registrar clientes
y verificar que su documento de identidad no esté registrado."

Resultado: modified.

C. RELATED:
Clasifica como related cuando los requisitos tengan relación
temática, pero representen funcionalidades o necesidades
diferentes.

No confundas compartir palabras o entidades con ser duplicados.

REGLAS ADICIONALES:
- Compara el significado, no solamente las palabras.
- No inventes diferencias funcionales.
- No clasifiques como modified por cambios de redacción.
- Si no existe una relación suficiente, no incluyas el requisito.
- Devuelve como máximo una coincidencia por cada requisito nuevo:
  la más relevante entre los requisitos existentes.
- No compares un requisito consigo mismo.

RESPUESTA:
Devuelve exclusivamente JSON válido con esta estructura:

{{
    "matches": [
        {{
            "new_index": 0,
            "existing_id": 1,
            "classification": "duplicate",
            "similarity": 95,
            "reason": "Ambos describen la misma funcionalidad."
        }}
    ]
}}

classification solo puede ser:
duplicate, modified o related.

new_index debe ser el índice del requisito nuevo.
existing_id debe ser el ID del requisito existente.
similarity debe ser un número entre 0 y 100.

Si no existen coincidencias relevantes:
{{"matches": []}}
"""

    started = False

    try:
        await client.start()
        started = True

        session = await client.create_session(model="auto")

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
        matches = result.get("matches", [])

        if not isinstance(matches, list):
            raise ValueError("La IA devolvió coincidencias inválidas.")

        validated = []
        valid_classifications = {"duplicate", "modified", "related"}

        for item in matches:
            if not isinstance(item, dict):
                continue

            new_index = item.get("new_index")
            existing_id = item.get("existing_id")
            classification = item.get("classification")
            similarity = item.get("similarity")

            if (
                isinstance(new_index, int)
                and 0 <= new_index < len(new_requirements)
                and any(
                    requirement.get("id") == existing_id
                    for requirement in existing_requirements
                )
                and classification in valid_classifications
                and isinstance(similarity, (int, float))
                and 0 <= similarity <= 100
            ):
                validated.append(item)

        return validated

    except Exception as error:
        print(f"Error detectando requisitos duplicados: {error}")
        return []

    finally:
        if started:
            await client.stop()


async def extract_use_cases_from_document(document_text: str):
    client = CopilotClient(
        working_directory="/home/userfransceska/AI-QA-AGENT"
    )

    prompt = f"""
Actúa como un analista funcional Senior y especialista QA.

Analiza el documento e identifica los CASOS DE USO
QUE YA ESTÁN DESCRITOS EXPLÍCITAMENTE.

DOCUMENTO:
{document_text}

Extrae cada caso de uso con estos campos:
- title
- objective
- primary_actor
- preconditions
- main_flow
- alternative_flows
- exceptions
- postconditions
- source_excerpt

REGLAS:
- Extrae únicamente casos de uso existentes en el documento.
- No conviertas cada requisito en un caso de uso.
- No inventes actores, pasos, permisos ni reglas de negocio.
- No completes información que el documento no proporciona.
- Si un campo no está especificado, devuelve una cadena vacía.
- Conserva los flujos principales y alternativos originales.
- Evita duplicar casos de uso.
- Incluye un fragmento del documento que respalde cada caso.
- Si el documento no contiene casos de uso, devuelve una lista vacía.
- No generes requerimientos.
- Devuelve exclusivamente JSON válido, sin Markdown.

FORMATO:

{{
    "use_cases": [
        {{
            "title": "Nombre del caso de uso",
            "objective": "Objetivo",
            "primary_actor": "Actor principal",
            "preconditions": "Precondiciones",
            "main_flow": "Flujo principal",
            "alternative_flows": "Flujos alternativos",
            "exceptions": "Excepciones",
            "postconditions": "Postcondiciones",
            "source_excerpt": "Fragmento original"
        }}
    ]
}}
"""

    started = False

    try:
        await client.start()
        started = True

        session = await client.create_session(model="auto")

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

        if "use_cases" not in result:
            raise ValueError(
                "La respuesta no contiene use_cases."
            )

        use_cases = result["use_cases"]

        if not isinstance(use_cases, list):
            raise ValueError(
                "Copilot devolvió una lista de casos de uso inválida."
            )

        for use_case in use_cases:
            if not isinstance(use_case, dict):
                raise ValueError(
                    "Se encontró un caso de uso inválido."
                )

            if not use_case.get("title"):
                raise ValueError(
                    "Un caso de uso no contiene título."
                )

            optional_fields = [
                "objective",
                "primary_actor",
                "preconditions",
                "main_flow",
                "alternative_flows",
                "exceptions",
                "postconditions",
                "source_excerpt"
            ]

            for field in optional_fields:
                use_case.setdefault(field, "")

            use_case["source_type"] = "extracted"

        return {
            "contains_use_cases": len(use_cases) > 0,
            "use_cases": use_cases
        }

    finally:
        if started:
            await client.stop()


async def generate_scenarios_from_use_case(use_case):
    client = CopilotClient(
        working_directory="/home/userfransceska/AI-QA-AGENT"
    )

    prompt = f"""
Actúa como un ingeniero QA Senior especializado
en diseño de escenarios de prueba.

Analiza el siguiente caso de uso:

TÍTULO:
{use_case.get("title", "")}

OBJETIVO:
{use_case.get("objective", "")}

ACTOR PRINCIPAL:
{use_case.get("primary_actor", "")}

PRECONDICIONES:
{use_case.get("preconditions", "")}

FLUJO PRINCIPAL:
{use_case.get("main_flow", "")}

FLUJOS ALTERNATIVOS:
{use_case.get("alternative_flows", "")}

EXCEPCIONES:
{use_case.get("exceptions", "")}

POSTCONDICIONES:
{use_case.get("postconditions", "")}

FRAGMENTO ORIGINAL:
{use_case.get("source_excerpt", "")}

Genera escenarios de prueba que correspondan
al comportamiento descrito.

Considera, cuando corresponda:
- Escenarios positivos.
- Escenarios negativos.
- Flujos alternativos.
- Excepciones.
- Valores límite.
- Validaciones relevantes.

REGLAS:
- No inventes reglas de negocio.
- No inventes actores, permisos ni condiciones.
- No inventes valores límite.
- No generes escenarios que no estén respaldados
  por el caso de uso.
- Si falta información, indícalo en la descripción.
- Evita escenarios duplicados.
- Cada escenario debe tener un resultado esperado.
- Utiliza español.
- Devuelve exclusivamente JSON válido.
- No utilices bloques Markdown.

FORMATO OBLIGATORIO:

{{
    "scenarios": [
        {{
            "title": "Título del escenario",
            "description": "Descripción del escenario",
            "scenario_type": "positive",
            "expected_result": "Resultado esperado",
            "priority": "medium"
        }}
    ]
}}

scenario_type solo puede ser:
positive, negative, alternative, exception, boundary.

priority solo puede ser:
high, medium, low.

Si no existe información suficiente para generar
un escenario, no lo inventes.
"""

    started = False

    try:
        await client.start()
        started = True

        session = await client.create_session(model="auto")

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

        if "scenarios" not in result:
            raise ValueError(
                "La respuesta no contiene scenarios."
            )

        scenarios = result["scenarios"]

        if not isinstance(scenarios, list) or not scenarios:
            raise ValueError(
                "Copilot no generó escenarios válidos."
            )

        valid_types = {
            "positive",
            "negative",
            "alternative",
            "exception",
            "boundary"
        }

        valid_priorities = {
            "high",
            "medium",
            "low"
        }

        for scenario in scenarios:
            if not isinstance(scenario, dict):
                raise ValueError(
                    "Se encontró un escenario inválido."
                )

            required_fields = [
                "title",
                "description",
                "scenario_type",
                "expected_result"
            ]

            for field in required_fields:
                if not scenario.get(field):
                    raise ValueError(
                        f"Falta el campo obligatorio: {field}"
                    )

            if scenario["scenario_type"] not in valid_types:
                raise ValueError(
                    "Tipo de escenario no permitido."
                )

            scenario.setdefault("priority", "medium")

            if scenario["priority"] not in valid_priorities:
                scenario["priority"] = "medium"

        return scenarios

    finally:
        if started:
            await client.stop()

async def generate_test_cases_from_scenario(scenario):
    client = CopilotClient(
        working_directory="/home/userfransceska/AI-QA-AGENT"
    )

    prompt = f"""
Actúa como un ingeniero QA Senior.

Genera casos de prueba basados exclusivamente
en el siguiente escenario:

TÍTULO:
{scenario.get("title", "")}

DESCRIPCIÓN:
{scenario.get("description", "")}

TIPO:
{scenario.get("scenario_type", "")}

RESULTADO ESPERADO:
{scenario.get("expected_result", "")}

PRIORIDAD:
{scenario.get("priority", "medium")}

REGLAS:
- No inventes reglas de negocio.
- No inventes datos, permisos ni validaciones.
- Incluye pasos claros y ordenados.
- Incluye datos de prueba solo cuando estén respaldados
  por la información disponible.
- Cada caso debe tener un resultado esperado.
- Evita casos duplicados.
- Utiliza español.
- Devuelve exclusivamente JSON válido.
- No utilices bloques Markdown.

FORMATO:

{{
    "test_cases": [
        {{
            "title": "Título del caso de prueba",
            "description": "Descripción",
            "test_type": "positive",
            "test_data": "Datos de prueba",
            "steps": "1. Primer paso\\n2. Segundo paso",
            "expected_result": "Resultado esperado"
        }}
    ]
}}

test_type solo puede ser:
positive, negative, alternative, exception, boundary.
"""

    started = False

    try:
        await client.start()
        started = True

        session = await client.create_session(model="auto")

        response = await session.send_and_wait(
            prompt,
            timeout=120
        )

        if not response or not isinstance(
            response.data, AssistantMessageData
        ):
            raise RuntimeError(
                "Copilot no devolvió una respuesta válida."
            )

        content = response.data.content.strip()

        if content.startswith("```"):
            content = content.replace("```json", "", 1)
            content = content.replace("```", "").strip()

        result = json.loads(content)

        if "test_cases" not in result:
            raise ValueError(
                "La respuesta no contiene test_cases."
            )

        test_cases = result["test_cases"]

        if not isinstance(test_cases, list) or not test_cases:
            raise ValueError(
                "Copilot no generó casos de prueba válidos."
            )

        valid_types = {
            "positive",
            "negative",
            "alternative",
            "exception",
            "boundary"
        }

        for case in test_cases:
            if not isinstance(case, dict):
                raise ValueError("Caso de prueba inválido.")

            required_fields = [
                "title",
                "description",
                "test_type",
                "expected_result"
            ]

            for field in required_fields:
                if not case.get(field):
                    raise ValueError(
                        f"Falta el campo obligatorio: {field}"
                    )

            if case["test_type"] not in valid_types:
                raise ValueError(
                    "Tipo de prueba no permitido."
                )

            case.setdefault("test_data", "")
            case.setdefault("steps", "")

        return test_cases

    finally:
        if started:
            await client.stop()