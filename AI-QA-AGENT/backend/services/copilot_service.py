

import json
import os
import sys
from importlib.metadata import version
from pathlib import Path

from copilot import CopilotClient
from copilot.session_events import AssistantMessageData

from backend.services.document_analysis import validate_document_analysis


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def create_copilot_client() -> CopilotClient:
    if os.name == "nt" and "WindowsApps" in sys.base_prefix:
        sdk_version = version("github-copilot-sdk")
        runtime_cache = (
            Path.home()
            / ".cache"
            / "ai-qa-agent"
            / "copilot-sdk"
            / sdk_version
        )
        os.environ.setdefault("COPILOT_CLI_EXTRACT_DIR", str(runtime_cache))

    working_directory = os.getenv(
        "COPILOT_WORKING_DIRECTORY",
        str(PROJECT_ROOT),
    )

    return CopilotClient(
        working_directory=working_directory,
    )


async def generate_test_cases(
    requirement_title: str,
    requirement_description: str
):
    client = create_copilot_client()

    prompt = f"""
Actúa como un ingeniero QA Senior especializado
en pruebas de software.

Analiza el siguiente requerimiento:

Título: {requirement_title}
Descripción: {requirement_description}

Genera casos de prueba en español y revisa estas dimensiones de cobertura:
- Camino feliz (positive).
- Alternativas válidas (alternative).
- Casos límite (boundary), solo si los límites están especificados.
- Escenarios negativos y manejo de errores (negative o exception).
Incluye las dimensiones que estén respaldadas por el requerimiento.
Revisa explícitamente las cuatro dimensiones. Si el requerimiento no aporta
datos suficientes para una dimensión, no inventes reglas y agrega
"[VACÍO / DUDA]" con la información que falta en la descripción.

Para cada caso incluye:
- title
- description
- test_type
- test_data
- steps en español con exactamente tres líneas Gherkin: Dado / Cuando / Entonces.
- expected_result

Reglas:
- No inventes reglas de negocio.
- Identifica información faltante.
- Evita casos duplicados.
- Utiliza criterios de calidad QA.
- No inventes límites que no estén especificados.
- Usa `test_type` con uno de estos valores: positive, alternative,
  boundary, negative o exception.
- Todo caso nuevo debe quedar pendiente para revisión humana de QA.
- En `steps`, no enumeres los pasos: usa una línea "Dado", una "Cuando"
  y una "Entonces".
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
      "steps": "Dado que el usuario está en el formulario.\\nCuando envía datos válidos.\\nEntonces el sistema permite el acceso.",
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


async def analyze_document_for_ingestion(
    document_text: str,
    manual_text: str | None = None,
):
    client = create_copilot_client()
    manual_provided = bool(manual_text and manual_text.strip())

    prompt = f"""
Actúa como analista funcional y QA Senior. Analiza el contenido recibido
y prepara un flujo trazable para revisión humana.

DOCUMENTO FUNCIONAL:
{document_text}

MANUAL DE USUARIO (puede estar vacío):
{manual_text or "[NO PROPORCIONADO]"}

REGLAS DE DERIVACIÓN:
1. Si hay requisitos y casos de uso explícitos, extrae ambos, vincula cada
   caso de uso con las claves de los requisitos que lo sustentan y genera
   escenarios para cada caso de uso.
2. Si hay requisitos pero no casos de uso, extrae los requisitos y deriva
   casos de uso estrictamente desde ellos; vincúlalos con las claves de
   requisito y genera sus escenarios.
3. Si hay casos de uso pero no requisitos, extrae los casos de uso e infiere
   requisitos funcionales verificables a partir de sus flujos; marca esos
   requisitos con source_type "inferred", vincúlalos y genera escenarios.
4. Si el documento funcional carece de actor, acción o resultado observable
   suficiente para derivar un caso verificable, marca requires_manual=true.
   Si no se proporcionó manual, no generes artefactos todavía: devuelve listas
   vacías y explica qué información necesitas.
5. Si se proporcionó manual, no vuelvas a solicitarlo. Si también es
   incompleto, deriva solo lo respaldado, informa los vacíos en
   information_gaps y devuelve una advertencia explícita en disclaimer.

REGLAS DE CALIDAD:
- No inventes reglas, actores, permisos, límites, requisitos ni resultados.
- Distingue lo explícito de lo inferido mediante source_type:
  requisitos: "extracted" o "inferred";
  casos de uso: "extracted" o "generated".
- Crea claves locales únicas para los artefactos (por ejemplo R1, R2 y CU1).
  requirement_keys debe referenciar las claves incluidas en requirements.
- Genera escenarios solo a partir de los flujos y criterios disponibles.
  Si el manual incompleto no permite escenarios seguros, devuelve una lista
  vacía para ese caso de uso e informa el vacío.
- En la descripción de cada escenario, usa Gherkin en español con Dado,
  Cuando y Entonces; no agregues pasos que no estén respaldados.
- Utiliza español y valores de prioridad high, medium o low.
- scenario_type solo puede ser positive, negative, alternative, exception o boundary.
- Devuelve exclusivamente JSON válido, sin Markdown ni texto adicional.

FORMATO OBLIGATORIO:
{{
  "assessment": {{
    "quality": "sufficient o insufficient",
    "requires_manual": false,
    "reason": "Justificación breve",
    "information_gaps": [],
    "disclaimer": ""
  }},
  "requirements": [
    {{
      "key": "R1",
      "title": "Título",
      "description": "Requisito verificable",
      "requirement_type": "Funcional",
      "priority": "medium",
      "acceptance_criteria": "Criterio respaldado",
      "source_excerpt": "Fragmento o base de inferencia",
      "source_type": "extracted o inferred"
    }}
  ],
  "use_cases": [
    {{
      "key": "CU1",
      "title": "Título del caso de uso",
      "objective": "Objetivo",
      "primary_actor": "Actor",
      "preconditions": "Precondiciones",
      "main_flow": "Flujo principal",
      "alternative_flows": "Flujos alternativos",
      "exceptions": "Excepciones",
      "postconditions": "Postcondiciones",
      "source_excerpt": "Fragmento respaldado",
      "source_type": "extracted o generated",
      "requirement_keys": ["R1"],
      "scenarios": [
        {{
          "title": "Título del escenario",
          "description": "Comportamiento comprobable",
          "scenario_type": "positive",
          "expected_result": "Resultado respaldado",
          "priority": "medium"
        }}
      ]
    }}
  ]
}}

Si requiere manual antes de generar, usa arrays vacíos. Si el manual fue
proporcionado pero es insuficiente, requiere_manual debe ser false, quality
debe ser insufficient e incluye el disclaimer y los vacíos.
"""

    started = False
    try:
        await client.start()
        started = True
        session = await client.create_session(model="auto")
        response = await session.send_and_wait(prompt, timeout=120)

        if not response or not isinstance(response.data, AssistantMessageData):
            raise RuntimeError("Copilot no devolvió un análisis documental válido.")

        content = response.data.content.strip()
        if content.startswith("```"):
            content = content.replace("```json", "", 1)
            content = content.replace("```", "").strip()

        return validate_document_analysis(
            json.loads(content),
            manual_provided=manual_provided,
        )
    finally:
        if started:
            await client.stop()


async def extract_requirements_from_document(
    document_text: str
):
    client = create_copilot_client()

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

    client = create_copilot_client()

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
    client = create_copilot_client()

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
    client = create_copilot_client()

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
    client = create_copilot_client()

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
- Revisa camino feliz, alternativas válidas, límites y escenarios negativos.
- Incluye solo los tipos respaldados por el escenario; no inventes límites.
- Si faltan datos para una dimensión, marca "[VACÍO / DUDA]" en la
  descripción y deja la aclaración a QA.
- Incluye pasos claros y ordenados.
- Redacta `steps` en exactamente tres líneas, sin numeración: una línea
  "Dado", una línea "Cuando" y una línea "Entonces". Conserva el lenguaje
  funcional; no inventes identificadores técnicos.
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
            "steps": "Dado que se cumple la precondición.\\nCuando ocurre la acción del escenario.\\nEntonces se observa el resultado esperado.",
            "expected_result": "Resultado esperado"
        }}
    ]
}}

test_type solo puede ser:
positive, negative, alternative, exception, boundary.
Genera los casos pertinentes por tipo de cobertura sin repetir el mismo
comportamiento; si el escenario no aporta una base para un tipo, no lo inventes.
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