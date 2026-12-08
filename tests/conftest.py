from datetime import timedelta
from contextlib import closing
import sqlite3

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, select

from app.database.db import db, make_engine
from app.database.models import Group, Subject, User, now
from app.main import app
from app.security.access import issue
from scripts.seed import seed


@pytest.fixture(scope="session")
def baseline(tmp_path_factory):
    path = tmp_path_factory.mktemp("baseline") / "fixture.sqlite"
    seed(path)
    snapshot = path.with_name("snapshot.sqlite")
    with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(snapshot)) as destination:
        source.backup(destination)
    return snapshot.read_bytes()


@pytest.fixture
def engine(tmp_path, baseline):
    path = tmp_path / "isolated.sqlite"
    path.write_bytes(baseline)
    database = make_engine(path)
    yield database
    database.dispose()


@pytest.fixture
def client(engine, monkeypatch):
    monkeypatch.setattr("app.main.initialize", lambda: SQLModel.metadata.create_all(engine))
    def isolated():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[db] = isolated
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def headers(engine):
    result = {}
    with Session(engine) as session:
        for role in ("student", "teacher", "admin"):
            user = session.exec(select(User).where(User.email == f"{role}@study.local")).first()
            result[role] = {"Authorization": f"Bearer {issue(session, user)}"}
        session.commit()
    return result


@pytest.fixture
def assignment(engine):
    with Session(engine) as session:
        return dict(title="Quality engineering", description="Assess integration behavior",
                    subject_id=session.exec(select(Subject.id)).first(), group_id=session.exec(select(Group.id)).first(),
                    deadline=(now() + timedelta(days=3)).isoformat())
