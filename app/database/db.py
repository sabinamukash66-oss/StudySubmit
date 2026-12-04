import os
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import event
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


def initialize():
    SQLModel.metadata.create_all(engine)


def db():
    with Session(engine) as session:
        yield session


def commit(session):
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Дерек бұрыннан бар немесе басқа жазбамен байланысты") from None
