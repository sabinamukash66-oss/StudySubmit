import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select
from sqlalchemy import func, inspect, text

from app.database.db import make_engine, upgrade_schema
from app.database.models import (Assignment, AuditLog, Grade, Group, LoginSession, Submission,
                                  SubmissionReview, Subject, User)
from scripts.seed import seed_demo_users


def test_connect_and_read(engine):
    with Session(engine) as session:
        assert len(session.exec(select(User)).all()) == 7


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
        User: 7,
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


def test_demo_students_and_teachers_are_seeded_once(engine):
    with Session(engine) as session:
        seed_demo_users(session)
        seed_demo_users(session)
        students = session.exec(select(User).where(User.email.like("student.demo%@study.local"))).all()
        teachers = session.exec(select(User).where(User.email.like("teacher.demo%@study.local"))).all()
        assert len(students) == 2
        assert len(teachers) == 2
        assert {student.group_id for student in students} == {2, 3}
        assert all(student.institutional_id and student.faculty and student.specialty and student.study_year
                   for student in students)
        assert all(teacher.institutional_id and teacher.faculty and teacher.specialty
                   and teacher.position and teacher.academic_degree and teacher.office for teacher in teachers)


def test_existing_database_gets_profile_columns_without_losing_users(tmp_path):
    path = tmp_path / "old-schema.sqlite"
    engine = make_engine(path)
    try:
        with engine.begin() as connection:
            connection.execute(text(
                'CREATE TABLE "user" (id INTEGER PRIMARY KEY, email VARCHAR, name VARCHAR, '
                'password_hash VARCHAR, role VARCHAR, group_id INTEGER, active BOOLEAN)'
            ))
            connection.execute(text(
                'INSERT INTO "user" (id,email,name,password_hash,role,active) '
                'VALUES (1,:email,:name,:password,:role,1)'
            ), {"email": "retained@study.local", "name": "Сақталған жазба",
                "password": "hash", "role": "student"})
        upgrade_schema(engine)
        names = {column["name"] for column in inspect(engine).get_columns("user")}
        assert {"institutional_id", "phone", "faculty", "specialty", "study_year",
                "position", "academic_degree", "office"} <= names
        with engine.connect() as connection:
            row = connection.execute(text('SELECT email,name FROM "user" WHERE id=1')).one()
            assert row == ("retained@study.local", "Сақталған жазба")
    finally:
        engine.dispose()
