import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.database.models import Assignment, Group, User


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
