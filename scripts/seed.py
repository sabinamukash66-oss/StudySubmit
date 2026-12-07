"""Populate a dedicated local teaching database. Never run against a deployment DB."""
import argparse
from datetime import timedelta
from pathlib import Path

from sqlmodel import Session, SQLModel, select

from app.demo import DEMO_PASSWORD
from app.database.db import make_engine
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


def seed(path):
    engine = make_engine(path)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as database:
        if database.exec(select(User.id)).first():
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/demo.sqlite")
    seed(parser.parse_args().db)
