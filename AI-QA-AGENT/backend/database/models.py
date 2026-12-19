
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Table
)

from sqlalchemy.orm import relationship

from sqlalchemy.sql import func

from backend.database.db import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    api_base_url = Column(String(500), nullable=True)
    status = Column(String(30), default="active")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    priority = Column(String(30), default="medium")

    # Información adicional extraída por Copilot
    requirement_type = Column(String(50), nullable=True)
    source_type = Column(String(30), nullable=False, default="unknown")
    acceptance_criteria = Column(Text, nullable=True)
    source_excerpt = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, index=True)
    requirement_id = Column(
    Integer,
    ForeignKey("requirements.id"),
    nullable=True
    )

    scenario_id = Column(
    Integer,
    ForeignKey("scenarios.id"),
    nullable=True
    )
    
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    test_type = Column(String(50), nullable=False)
    expected_result = Column(Text, nullable=False)
    test_data = Column(Text, nullable=True)
    steps = Column(Text, nullable=True)
    status = Column(String(30), default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class TestExecution(Base):
    __tablename__ = "test_executions"

    id = Column(Integer, primary_key=True, index=True)

    test_case_id = Column(
        Integer,
        ForeignKey("test_cases.id"),
        nullable=False
    )

    execution_status = Column(
        String(30),
        nullable=False,
        default="pending"
    )

    actual_result = Column(Text, nullable=True)
    observations = Column(Text, nullable=True)
    evidence = Column(Text, nullable=True)

    executed_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

use_case_requirements = Table(
    "use_case_requirements",
    Base.metadata,

    Column(
        "use_case_id",
        Integer,
        ForeignKey("use_cases.id"),
        primary_key=True
    ),

    Column(
        "requirement_id",
        Integer,
        ForeignKey("requirements.id"),
        primary_key=True
    )
    
    
)


class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(Integer, primary_key=True, index=True)

    use_case_id = Column(
        Integer,
        ForeignKey("use_cases.id"),
        nullable=False
    )

    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)

    # positive, negative, alternative, exception, boundary
    scenario_type = Column(String(50), nullable=False)

    expected_result = Column(Text, nullable=True)
    priority = Column(String(30), default="medium")

    status = Column(String(30), default="pending")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    use_case = relationship("UseCase", backref="scenarios")


class UseCase(Base):
    __tablename__ = "use_cases"

    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=False
    )

    title = Column(String(200), nullable=False)
    objective = Column(Text, nullable=True)
    primary_actor = Column(String(200), nullable=True)

    preconditions = Column(Text, nullable=True)
    main_flow = Column(Text, nullable=True)
    alternative_flows = Column(Text, nullable=True)
    exceptions = Column(Text, nullable=True)
    postconditions = Column(Text, nullable=True)

    # Origen del caso de uso:
    # extracted, generated o complemented
    source_type = Column(String(30), nullable=False)

    source_excerpt = Column(Text, nullable=True)

    status = Column(String(30), default="pending")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    requirements = relationship(
    "Requirement",
    secondary=use_case_requirements,
    backref="use_cases"
)

class RequirementVersion(Base):
    __tablename__ = "requirement_versions"

    id = Column(Integer, primary_key=True, index=True)

    requirement_id = Column(
        Integer,
        ForeignKey("requirements.id"),
        nullable=False
    )

    # Información de la versión anterior
    old_title = Column(String(200), nullable=False)
    old_description = Column(Text, nullable=False)
    old_priority = Column(String(30), nullable=True)
    old_requirement_type = Column(String(50), nullable=True)
    old_acceptance_criteria = Column(Text, nullable=True)

    # Información de la nueva versión
    new_title = Column(String(200), nullable=False)
    new_description = Column(Text, nullable=False)
    new_priority = Column(String(30), nullable=True)
    new_requirement_type = Column(String(50), nullable=True)
    new_acceptance_criteria = Column(Text, nullable=True)

    # Decisión de QA
    status = Column(String(30), default="pending")
    review_date = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
