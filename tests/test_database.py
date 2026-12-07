import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select
from sqlalchemy import func

from app.database.models import (Assignment, AuditLog, Grade, Group, LoginSession, Submission,
                                  SubmissionReview, Subject, User)


def test_connect_and_read(engine):
    with Session(engine) as session:
        assert len(session.exec(select(User)).all()) == 3


def test_insert_update_delete_commit(engine):
    with Session(engine) as session:
        group = Group(name="DB test")
        session.add(group)
        session.commit()
        identifier = group.id
    with Session(engine) as session:
        group = session.get(Group, identifier)
        assert group.name == "DB test"
        group.name = "Changed"
        session.commit()
    with Session(engine) as session:
        group = session.get(Group, identifier)
        assert group.name == "Changed"
        session.delete(group)
        session.commit()
    with Session(engine) as session:
        assert session.get(Group, identifier) is None


def test_rollback(engine):
    with Session(engine) as session:
        before = session.exec(select(Group.name).order_by(Group.name)).all()
        session.add(Group(name="temporary"))
        session.flush()
        session.add(Group())
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()
        assert session.exec(select(Group.name).order_by(Group.name)).all() == before


def test_foreign_key(engine):
    with Session(engine) as session:
        item = session.exec(select(Assignment)).first()
        item.group_id = 99999
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        assert item.group_id != 99999


def test_seed_contains_representative_records(engine):
    expected = {
        Group: 3,
        Subject: 3,
        User: 3,
        Assignment: 6,
        Submission: 3,
        Grade: 3,
        SubmissionReview: 3,
        AuditLog: 3,
    }
    with Session(engine) as session:
        for model, minimum in expected.items():
            total = session.exec(select(func.count()).select_from(model)).one()
            assert total >= minimum, f"{model.__name__} should have at least {minimum} seed rows"
        # Login sessions are intentionally empty: demo users must authenticate and receive fresh tokens.
        assert session.exec(select(func.count()).select_from(LoginSession)).one() == 0
