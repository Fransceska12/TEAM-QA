
import os

from sqlalchemy import create_engine
from sqlalchemy import inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./ai_qa_agent.db",
)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def ensure_schema_compatibility():
    inspector = inspect(engine)
    if "requirements" not in inspector.get_table_names():
        return

    columns = {
        column["name"]
        for column in inspector.get_columns("requirements")
    }
    if "source_type" in columns:
        return

    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE requirements "
                "ADD COLUMN source_type VARCHAR(30) NOT NULL DEFAULT 'unknown'"
            )
        )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
