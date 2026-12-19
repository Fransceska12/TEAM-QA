import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database.db import Base
from backend.database.models import (
    Project,
    Requirement,
    Scenario,
    TestCase,
    TestExecution,
    UseCase,
)
from backend.routers.reports import build_report
from backend.services.project_test_cases import get_project_test_cases


class ProjectWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(bind=self.engine)
        self.session = sessionmaker(bind=self.engine)()

        self.project = Project(name="Demo")
        other_project = Project(name="Other")
        self.session.add_all([self.project, other_project])
        self.session.flush()

        requirement = Requirement(
            project_id=self.project.id,
            title="Login",
            description="Permitir iniciar sesión",
        )
        use_case = UseCase(
            project_id=self.project.id,
            title="Login de usuario",
            source_type="extracted",
        )
        other_requirement = Requirement(
            project_id=other_project.id,
            title="Search",
            description="Permitir buscar",
        )
        self.session.add_all([requirement, use_case, other_requirement])
        self.session.flush()

        scenario = Scenario(
            use_case_id=use_case.id,
            title="Credenciales correctas",
            scenario_type="positive",
        )
        self.session.add(scenario)
        self.session.flush()

        self.pending_case = TestCase(
            requirement_id=requirement.id,
            title="Login pendiente",
            description="Revisar el caso",
            test_type="positive",
            expected_result="Acceso permitido",
            status="pending",
        )
        self.approved_case = TestCase(
            scenario_id=scenario.id,
            title="Login aprobado",
            description="Ejecutar el caso",
            test_type="positive",
            expected_result="Acceso permitido",
            status="approved",
        )
        self.other_case = TestCase(
            requirement_id=other_requirement.id,
            title="Caso de otro proyecto",
            description="No debe aparecer",
            test_type="positive",
            expected_result="Resultado",
            status="pending",
        )
        self.session.add_all([
            self.pending_case,
            self.approved_case,
            self.other_case,
        ])
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_project_cases_include_requirement_and_scenario_paths_only(self):
        cases = get_project_test_cases(self.session, self.project.id)

        self.assertEqual(
            {case.id for case in cases},
            {self.pending_case.id, self.approved_case.id},
        )

    def test_report_counts_latest_execution_per_case(self):
        self.session.add_all([
            TestExecution(
                test_case_id=self.approved_case.id,
                execution_status="passed",
                actual_result="Acceso permitido",
            ),
            TestExecution(
                test_case_id=self.approved_case.id,
                execution_status="failed",
                actual_result="Error inesperado",
            ),
        ])
        self.session.commit()

        report = build_report(
            self.session,
            get_project_test_cases(self.session, self.project.id),
            self.project.name,
        )

        self.assertEqual(report["test_cases"]["total"], 2)
        self.assertEqual(report["test_cases"]["pending_validation"], 1)
        self.assertEqual(report["test_cases"]["approved"], 1)
        self.assertEqual(report["executions"]["records"], 2)
        self.assertEqual(report["executions"]["cases_executed"], 1)
        self.assertEqual(report["executions"]["latest_passed"], 0)
        self.assertEqual(report["executions"]["latest_failed"], 1)


if __name__ == "__main__":
    unittest.main()
