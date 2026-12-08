"""Populate a dedicated local teaching database. Never run against a deployment DB."""
import argparse
from datetime import timedelta
from pathlib import Path

from sqlmodel import Session, SQLModel, select

from app.demo import DEMO_PASSWORD
from app.database.db import make_engine, upgrade_schema
from app.database.models import Assignment, AuditLog, Grade, Group, Subject, Submission, SubmissionReview, User, now
from app.security.access import passwords

TITLES = [
    ("REST API жобалау", "FastAPI көмегімен тапсырмаларды басқару маршрутын жобалаңыз."),
    ("Дерекқор транзакциялары", "SQLite транзакциясында COMMIT пен ROLLBACK нәтижелерін салыстырыңыз."),
    ("Интеграциялық тесттер", "HTTP жауаптарының күй кодтарын және мазмұнын тексеріңіз."),
    ("Қолжетімді интерфейс", "Оқу сервисінің мобильді интерфейсін зерттеп, қорытынды жазыңыз."),
    ("Жүйе өнімділігі", "Жауап уақытын өлшеп, өнімділік есебін тіркеңіз."),
    ("Деректерді визуалдау", "Оқу үлгерімі бойынша диаграмма әзірлеңіз."),
]

DEMO_USERS = [
    ("student@study.local", "Айару Сәрсен", "student", "АТ-25", {
        "institutional_id": "ST-2026-001", "faculty": "Ақпараттық технологиялар факультеті",
        "specialty": "Ақпараттық жүйелер", "study_year": 2,
    }),
    ("student.demo01@study.local", "Әсем Қанат", "student", "АТ-26", {
        "institutional_id": "ST-2026-002", "faculty": "Ақпараттық технологиялар факультеті",
        "specialty": "Ақпараттық жүйелер", "study_year": 2,
    }),
    ("student.demo02@study.local", "Нұрсұлтан Ерлан", "student", "АТ-27", {
        "institutional_id": "ST-2026-003", "faculty": "Ақпараттық технологиялар факультеті",
        "specialty": "Бағдарламалық инженерия", "study_year": 3,
    }),
    ("teacher@study.local", "Әлихан Нұрлан", "teacher", None, {
        "institutional_id": "TC-2026-001", "faculty": "Ақпараттық технологиялар факультеті",
        "specialty": "Ақпараттық жүйелер және бағдарламалау", "position": "Аға оқытушы",
        "academic_degree": "Магистр", "office": "А-214",
    }),
    ("teacher.demo01@study.local", "Мадина Серік", "teacher", None, {
        "institutional_id": "TC-2026-002", "faculty": "Ақпараттық технологиялар факультеті",
        "specialty": "Деректер қоры және ақпараттық жүйелер", "position": "Оқытушы",
        "academic_degree": "Магистр", "office": "А-216",
    }),
    ("teacher.demo02@study.local", "Ермек Талғат", "teacher", None, {
        "institutional_id": "TC-2026-003", "faculty": "Ақпараттық технологиялар факультеті",
        "specialty": "Бағдарламалық инженерия", "position": "Аға оқытушы",
        "academic_degree": "Техника ғылымдарының магистрі", "office": "А-218",
    }),
]


def seed_demo_users(database):
    """Ensure representative student and teacher rows exist in a local demo DB."""
    groups = {group.name: group for group in database.exec(select(Group)).all()}
    for group_name in ("АТ-26", "АТ-27"):
        if group_name not in groups:
            group = Group(name=group_name)
            database.add(group)
            database.flush()
            groups[group_name] = group

    existing = {user.email: user for user in database.exec(select(User)).all()}
    encoded = passwords.hash(DEMO_PASSWORD)
    for email, name, role, group_name, details in DEMO_USERS:
        account = existing.get(email)
        if account is None:
            account = User(email=email, name=name, role=role, password_hash=encoded,
                           group_id=groups[group_name].id if group_name else None, **details)
            database.add(account)
            continue
        for field, value in details.items():
            if getattr(account, field, None) in (None, ""):
                setattr(account, field, value)
    database.commit()


def seed_course_material(database):
    """Create representative, repeatable coursework for the requested subject."""
    course_name = "Ақпараттық жүйелердің қолданбалы бағдарламалық жасақтамасы"
    course = database.exec(select(Subject).where(Subject.name == course_name)).first()
    if course is None:
        course = Subject(name=course_name)
        database.add(course)
        database.flush()

    groups = {group.name: group for group in database.exec(select(Group)).all()}
    teachers = {user.email: user for user in database.exec(select(User).where(User.role == "teacher")).all()}
    coursework = [
        ("Қолданбалы жүйенің талаптарын талдау", "Пайдаланушы қажеттіліктерін функционалдық және функционалдық емес талаптарға бөліп, жүйе шекарасын сипаттаңыз.", "АТ-25", "teacher@study.local", 9),
        ("Ақпараттық жүйенің UML моделін әзірлеу", "Use case және компоненттер диаграммасын жасап, негізгі пайдаланушы сценарийлерін түсіндіріңіз.", "АТ-26", "teacher.demo01@study.local", 12),
        ("Қолданбалы жүйенің деректер қорын жобалау", "Нысандарды, кілттерді және байланыстарды анықтап, ER-модель мен кестелер құрылымын ұсыныңыз.", "АТ-27", "teacher.demo02@study.local", 15),
        ("Бағдарламалық модульді тестілеу жоспары", "Тест-кейстерді күтілетін нәтижелерімен бірге құрып, тәуекелі жоғары талаптарды белгілеңіз.", "АТ-25", "teacher@study.local", 18),
    ]
    existing = {(item.title, item.group_id) for item in database.exec(select(Assignment)).all()}
    for title, description, group_name, teacher_email, days in coursework:
        group = groups.get(group_name)
        teacher = teachers.get(teacher_email)
        if group is None or teacher is None or (title, group.id) in existing:
            continue
        database.add(Assignment(title=title, description=description, subject_id=course.id,
                                group_id=group.id, teacher_id=teacher.id, deadline=now() + timedelta(days=days)))
    database.commit()


def seed(path):
    engine = make_engine(path)
    SQLModel.metadata.create_all(engine)
    upgrade_schema(engine)
    with Session(engine) as database:
        if database.exec(select(User.id)).first():
            seed_demo_users(database)
            seed_course_material(database)
            return
        group, other, third_group = Group(name="АТ-25"), Group(name="АТ-26"), Group(name="АТ-27")
        api, design, programming = (
            Subject(name="Ақпараттық жүйелер"),
            Subject(name="Цифрлық дизайн"),
            Subject(name="Бағдарламалау негіздері"),
        )
        database.add_all([group, other, third_group, api, design, programming])
        database.flush()
        encoded = passwords.hash(DEMO_PASSWORD)
        student = User(email="student@study.local", name="Айару Сәрсен", role="student", group_id=group.id, password_hash=encoded)
        teacher = User(email="teacher@study.local", name="Әлихан Нұрлан", role="teacher", password_hash=encoded)
        database.add_all([student, teacher, User(email="admin@study.local", name="Дана Ермек", role="admin", password_hash=encoded)])
        database.flush()
        for index, (title, description) in enumerate(TITLES):
            assignment = Assignment(title=title, description=description, subject_id=(api if index < 3 else design).id,
                                    group_id=group.id, teacher_id=teacher.id, deadline=now() + timedelta(days=index * 3 + 2))
            database.add(assignment)
            database.flush()
            if index < 3:
                attachment = Submission(assignment_id=assignment.id, student_id=student.id, filename="оқу-үлгісі.pdf",
                                        content=(Path(__file__).parent / "sample.pdf").read_bytes(),
                                        submitted=now() - timedelta(days=5 - index))
                database.add(attachment)
                database.flush()
                score = (88, 95, 90)[index]
                comment = "Талаптар орындалды. Қорытындыны өз мысалыңызбен толықтырыңыз."
                database.add(Grade(submission_id=attachment.id, teacher_id=teacher.id, score=score, comment=comment))
                database.add(SubmissionReview(
                    submission_id=attachment.id, status="graded", comment=comment,
                    completion=(35, 38, 36)[index], accuracy=(26, 29, 27)[index],
                    quality=(18, 19, 18)[index], timeliness=(9, 9, 9)[index],
                ))
        database.add_all([
            AuditLog(actor_id=student.id, event="account_registered"),
            AuditLog(actor_id=teacher.id, event="assignment_created"),
            AuditLog(actor_id=teacher.id, event="submission_graded"),
        ])
        database.commit()
        seed_demo_users(database)
        seed_course_material(database)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/demo.sqlite")
    seed(parser.parse_args().db)
