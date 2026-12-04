"""Populate a dedicated local teaching database. Never run against a deployment DB."""
import argparse
from datetime import timedelta
from pathlib import Path

from sqlmodel import Session, SQLModel, select

from app.database.db import make_engine
from app.database.models import Assignment, Grade, Group, Subject, Submission, User, now
from app.security.access import passwords

DEMO_PASSWORD = "StudyDemo-2026!"  # nosec B105 - public local teaching credential
TITLES = [
    ("REST API жобалау", "FastAPI көмегімен тапсырмаларды басқару маршрутын жобалаңыз."),
    ("Дерекқор транзакциялары", "SQLite транзакциясында COMMIT пен ROLLBACK нәтижелерін салыстырыңыз."),
    ("Интеграциялық тесттер", "HTTP жауаптарының күй кодтарын және мазмұнын тексеріңіз."),
    ("Қолжетімді интерфейс", "Оқу сервисінің мобильді интерфейсін зерттеп, қорытынды жазыңыз."),
    ("Жүйе өнімділігі", "Жауап уақытын өлшеп, өнімділік есебін тіркеңіз."),
    ("Деректерді визуалдау", "Оқу үлгерімі бойынша диаграмма әзірлеңіз."),
]


def seed(path):
    engine = make_engine(path)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as database:
        if database.exec(select(User.id)).first():
            return
        group, other = Group(name="АТ-25"), Group(name="АТ-26")
        api, design = Subject(name="Ақпараттық жүйелер"), Subject(name="Цифрлық дизайн")
        database.add_all([group, other, api, design])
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
                if index < 2:
                    database.add(Grade(submission_id=attachment.id, teacher_id=teacher.id, score=88 + 7 * index,
                                       comment="Талаптар орындалды. Қорытындыны өз мысалыңызбен толықтырыңыз."))
        database.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/demo.sqlite")
    seed(parser.parse_args().db)
