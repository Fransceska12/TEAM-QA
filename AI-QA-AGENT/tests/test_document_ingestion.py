import asyncio
import unittest
from io import BytesIO
from unittest.mock import AsyncMock, patch

from fastapi import UploadFile
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from backend.database import db as database
from backend.database.db import Base
from backend.database.models import Project, Requirement, Scenario, UseCase
from backend.routers import documents
from backend.services.document_analysis import validate_document_analysis


def build_analysis(
    *,
    requires_manual=False,
    quality="sufficient",
    requirements=None,
    use_cases=None,
    information_gaps=None,
    disclaimer="",
):
    return {
        "assessment": {
            "quality": quality,
            "requires_manual": requires_manual,
            "reason": "Falta detalle operativo." if requires_manual else "Información verificable.",
            "information_gaps": information_gaps or [],
            "disclaimer": disclaimer,
        },
        "requirements": requirements or [],
        "use_cases": use_cases or [],
    }


def sample_requirement(source_type="extracted"):
    return {
        "key": "R1",
        "title": "Acceso",
        "description": "El usuario puede iniciar sesión.",
        "requirement_type": "Funcional",
        "priority": "high",
        "acceptance_criteria": "Acceso permitido con credenciales válidas.",
        "source_excerpt": "El usuario inicia sesión.",
        "source_type": source_type,
    }


def sample_use_case(source_type="generated"):
    return {
        "key": "CU1",
        "title": "Inicio de sesión",
        "objective": "Permitir el acceso.",
        "primary_actor": "Usuario",
        "preconditions": "El usuario tiene una cuenta.",
        "main_flow": "Ingresa credenciales y envía el formulario.",
        "alternative_flows": "",
        "exceptions": "",
        "postconditions": "La sesión queda iniciada.",
        "source_excerpt": "El usuario inicia sesión.",
        "source_type": source_type,
        "requirement_keys": ["R1"],
        "scenarios": [
            {
                "title": "Credenciales válidas",
                "description": (
                    "Dado que el usuario tiene credenciales válidas\n"
                    "Cuando envía el formulario de acceso\n"
                    "Entonces el sistema inicia su sesión"
                ),
                "scenario_type": "positive",
                "expected_result": "El usuario accede al sistema.",
                "priority": "medium",
            }
        ],
    }


class DocumentAnalysisValidationTests(unittest.TestCase):
    def test_requires_manual_returns_no_artifacts_without_manual(self):
        result = validate_document_analysis(
            build_analysis(requires_manual=True),
        )

        self.assertEqual(result["requirements"], [])
        self.assertEqual(result["use_cases"], [])
        self.assertTrue(result["assessment"]["requires_manual"])

    def test_manual_analysis_rejects_broken_requirement_traceability(self):
        use_case = sample_use_case()
        use_case["requirement_keys"] = ["R2"]

        with self.assertRaisesRegex(ValueError, "requisitos desconocidos"):
            validate_document_analysis(
                build_analysis(
                    requirements=[sample_requirement()],
                    use_cases=[use_case],
                ),
                manual_provided=True,
            )

    def test_manual_analysis_continues_with_partial_artifacts_and_gaps(self):
        result = validate_document_analysis(
            build_analysis(
                quality="insufficient",
                requirements=[sample_requirement("inferred")],
                use_cases=[sample_use_case("extracted")],
                information_gaps=["No se especifican límites."],
            ),
            manual_provided=True,
        )

        self.assertEqual(result["requirements"][0]["source_type"], "inferred")
        self.assertEqual(result["use_cases"][0]["source_type"], "extracted")
        self.assertEqual(
            result["assessment"]["information_gaps"],
            ["No se especifican límites."],
        )


class DocumentIngestionRouteTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(bind=self.engine)
        self.session = sessionmaker(bind=self.engine)()
        self.project = Project(name="Ingestion demo")
        self.session.add(self.project)
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def upload(self, filename="functional.md"):
        return UploadFile(filename=filename, file=BytesIO(b"contenido funcional"))

    def run_route(self, *, analysis, manual_file=None):
        with (
            patch.object(
                documents,
                "extract_text_from_document",
                return_value="Documento funcional",
            ),
            patch.object(
                documents,
                "analyze_document_for_ingestion",
                new=AsyncMock(return_value=analysis),
            ),
            patch.object(
                documents,
                "detect_semantic_duplicates",
                new=AsyncMock(return_value=[]),
            ),
        ):
            return asyncio.run(
                documents.analyze_document(
                    project_id=self.project.id,
                    file=self.upload(),
                    manual_file=manual_file,
                    db=self.session,
                )
            )

    def test_requirement_only_ingestion_derives_and_links_use_case_scenario(self):
        response = self.run_route(
            analysis=build_analysis(
                requirements=[sample_requirement()],
                use_cases=[sample_use_case("generated")],
            )
        )

        requirement = self.session.query(Requirement).one()
        use_case = self.session.query(UseCase).one()
        scenario = self.session.query(Scenario).one()
        self.assertEqual(response["analysis_mode"], "requirements_only")
        self.assertEqual(requirement.source_type, "extracted")
        self.assertEqual(use_case.source_type, "generated")
        self.assertEqual(use_case.requirements[0].id, requirement.id)
        self.assertEqual(scenario.status, "pending")
        self.assertEqual(response["total_scenarios_saved"], 1)

    def test_mixed_document_extracts_and_links_both_artifact_types(self):
        response = self.run_route(
            analysis=build_analysis(
                requirements=[sample_requirement("extracted")],
                use_cases=[sample_use_case("extracted")],
            )
        )

        self.assertEqual(response["analysis_mode"], "requirements_and_use_cases")
        requirement = self.session.query(Requirement).one()
        use_case = self.session.query(UseCase).one()
        self.assertEqual(requirement.source_type, "extracted")
        self.assertEqual(use_case.source_type, "extracted")
        self.assertEqual(use_case.requirements[0].id, requirement.id)

    def test_insufficient_document_requests_manual_without_persisting_artifacts(self):
        response = self.run_route(
            analysis=build_analysis(
                requires_manual=True,
                quality="insufficient",
                information_gaps=["Falta describir las acciones del usuario."],
            )
        )

        self.assertEqual(response["document_type"], "manual_required")
        self.assertTrue(response["needs_manual"])
        self.assertEqual(self.session.query(Requirement).count(), 0)
        self.assertEqual(self.session.query(UseCase).count(), 0)
        self.assertEqual(self.session.query(Scenario).count(), 0)

    def test_use_case_only_infers_requirement_and_sets_provenance(self):
        response = self.run_route(
            analysis=build_analysis(
                requirements=[sample_requirement("inferred")],
                use_cases=[sample_use_case("extracted")],
            )
        )

        self.assertEqual(response["analysis_mode"], "use_cases_only")
        self.assertEqual(self.session.query(Requirement).one().source_type, "inferred")
        self.assertEqual(self.session.query(UseCase).one().source_type, "extracted")

    def test_incomplete_manual_is_processed_with_disclaimer(self):
        manual_file = UploadFile(
            filename="manual.md",
            file=BytesIO(b"manual parcialmente completo"),
        )
        response = self.run_route(
            analysis=build_analysis(
                quality="insufficient",
                requirements=[sample_requirement("inferred")],
                use_cases=[sample_use_case("extracted")],
                information_gaps=["No se detallan los errores posibles."],
            ),
            manual_file=manual_file,
        )

        self.assertTrue(response["manual_provided"])
        self.assertIn("manual de usuario también es incompleto", response["assessment"]["disclaimer"])
        self.assertEqual(response["assessment"]["information_gaps"], [
            "No se detallan los errores posibles."
        ])


class SchemaCompatibilityTests(unittest.TestCase):
    def test_adds_requirement_source_column_without_losing_existing_rows(self):
        engine = create_engine("sqlite://")
        try:
            with engine.begin() as connection:
                connection.execute(text(
                    "CREATE TABLE requirements "
                    "(id INTEGER PRIMARY KEY, title TEXT NOT NULL)"
                ))
                connection.execute(text(
                    "INSERT INTO requirements (id, title) VALUES (7, 'Existing')"
                ))

            with patch.object(database, "engine", engine):
                database.ensure_schema_compatibility()

            columns = {
                column["name"]
                for column in inspect(engine).get_columns("requirements")
            }
            with engine.connect() as connection:
                row = connection.execute(
                    text(
                        "SELECT id, title, source_type FROM requirements WHERE id = 7"
                    )
                ).one()

            self.assertIn("source_type", columns)
            self.assertEqual(tuple(row), (7, "Existing", "unknown"))
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
