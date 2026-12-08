import os
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import event, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, SQLModel, create_engine


def make_engine(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{path}", connect_args={"check_same_thread": False},
        pool_size=10, max_overflow=30, pool_timeout=5, hide_parameters=True,
    )

    @event.listens_for(engine, "connect")
    def configure(connection, _):
        with connection:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=5000")
            connection.execute("PRAGMA journal_mode=WAL")

    return engine


engine = make_engine(os.getenv("STUDYSUBMIT_DB", "data/studysubmit.sqlite"))


USER_PROFILE_COLUMNS = {
    "institutional_id": "VARCHAR(40)",
    "phone": "VARCHAR(32)",
    "faculty": "VARCHAR(120)",
    "specialty": "VARCHAR(160)",
    "study_year": "INTEGER",
    "position": "VARCHAR(120)",
    "academic_degree": "VARCHAR(120)",
    "office": "VARCHAR(60)",
}


def upgrade_schema(database_engine):
    """Add profile columns to existing SQLite files without changing stored accounts."""
    if not inspect(database_engine).has_table("user"):
        return
    existing = {column["name"] for column in inspect(database_engine).get_columns("user")}
    with database_engine.begin() as connection:
        for name, sql_type in USER_PROFILE_COLUMNS.items():
            if name not in existing:
                connection.execute(text(f'ALTER TABLE "user" ADD COLUMN "{name}" {sql_type}'))


def initialize():
    SQLModel.metadata.create_all(engine)
    upgrade_schema(engine)


def db():
    with Session(engine) as session:
        yield session


def commit(session):
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Дерек бұрыннан бар немесе басқа жазбамен байланысты") from None
