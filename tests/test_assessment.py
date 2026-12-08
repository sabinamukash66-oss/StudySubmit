from datetime import timedelta

import pytest
from sqlalchemy import inspect
from sqlmodel import Session, SQLModel

from app.database.models import Assignment, Grade, SubmissionReview, now
from scripts.seed import DEMO_PASSWORD

CRITERIA = {"completion": 35, "accuracy": 28, "quality": 18, "timeliness": 7}


def test_review_resubmission_and_rubric(client, headers, assignment, engine):
    teacher, student = headers["teacher"], headers["student"]
    created = client.post("/assignments", headers=teacher, json=assignment)
    assert created.status_code == 201
    assignment_id = created.json()["id"]
    path = f"/submissions/{assignment_id}"
    upload = client.post(path, headers=student, files={"file": ("initial.pdf", b"%PDF-1.4")})
    assert upload.status_code == 201
    identifier = upload.json()["id"]
    review = f"/submissions/{identifier}/review"
    grade = f"/submissions/{identifier}/grade"
    assert client.put(review, headers=student, json={"status": "in_review"}).status_code == 403
    assert client.put(review, headers=teacher, json={"status": "in_review"}).json()["status"] == "in_review"
    assert client.put(review, headers=teacher, json={"status": "revision_required"}).status_code == 422
    returned = client.put(review, headers=teacher, json={"status": "revision_required", "comment": "Есепті толықтырыңыз"})
    assert returned.status_code == 200
    journal = client.get("/grades", headers=student, params={"status": "revision_required"}).json()
    assert len(journal) == 1
    assert journal[0]["comment"] == "Есепті толықтырыңыз"
    assert journal[0]["score"] is None
    assert client.put(grade, headers=teacher, json={"criteria": CRITERIA}).status_code == 409
    with Session(engine) as db:
        item = db.get(Assignment, assignment_id)
        item.deadline = now() - timedelta(minutes=2)
        db.commit()
    updated = client.post(path, headers=student, files={"file": ("updated.pdf", b"%PDF-2.0")})
    assert updated.status_code == 201
    assert updated.json()["id"] == identifier
    assert client.get(f"/submissions/{identifier}/file", headers=teacher).content == b"%PDF-2.0"
    assert client.post(path, headers=student, files={"file": ("copy.pdf", b"%PDF-2.0")}).status_code == 409
    assessed = client.put(grade, headers=teacher, json={"criteria": CRITERIA, "comment": "Жақсы жұмыс"})
    assert assessed.status_code == 200
    assert assessed.json()["score"] == 88
    student_row = next(row for row in client.get("/grades", headers=student).json() if row["id"] == identifier)
    assert (student_row["score"], student_row["max_score"], student_row["status"]) == (88, 100, "graded")
    assert student_row["criteria"] == CRITERIA
    assert student_row["comment"] == "Жақсы жұмыс"
    assert student_row["reviewed_at"]
    assert student_row["subject_name"] and student_row["group_name"] and student_row["teacher_name"]
    selection = {"subject_id": student_row["subject_id"], "group_id": student_row["group_id"],
                 "student_id": student_row["student_id"], "status": "graded"}
    teacher_rows = client.get("/grades", headers=teacher, params=selection).json()
    assert student_row in teacher_rows
    assert client.get("/grades", headers=teacher, params={**selection, "student_id": 999999}).json() == []


@pytest.mark.parametrize(("criteria", "field"), [
    ({"completion": 41}, "completion"), ({"accuracy": 31}, "accuracy"),
    ({"quality": -1}, "quality"), ({"timeliness": 10.5}, "timeliness"),
])
def test_grade_criteria_validation(client, headers, criteria, field):
    response = client.put("/submissions/1/grade", headers=headers["teacher"],
                          json={"criteria": {**CRITERIA, **criteria}})
    assert response.status_code == 422
    assert response.json()["fields"][0]["path"] == ["body", "criteria", field]
    assert response.json()["detail"] != "Енгізілген деректерді тексеріңіз"


def test_status_change_hides_previous_grade(client, headers):
    teacher, student = headers["teacher"], headers["student"]
    assert client.put("/submissions/1/review", headers=teacher,
                      json={"status": "revision_required", "comment": "Талдауды толықтырыңыз"}).status_code == 200
    row = next(row for row in client.get("/grades", headers=student).json() if row["id"] == 1)
    assert (row["status"], row["score"], row["criteria"]) == ("revision_required", None, None)
    assert row["comment"] == "Талдауды толықтырыңыз"


def test_subject_progress_and_teacher_group_average(client, headers):
    student = client.get("/dashboard", headers=headers["student"]).json()
    assert (student["completed"], student["progress_percentage"]) == (3, 37.5)
    subjects = client.get("/subjects/progress", headers=headers["student"]).json()
    assert len(subjects) == 3
    assert sum(row["assignment_count"] for row in subjects) == 8
    assert sum(row["completed_count"] for row in subjects) == 3
    assessed = next(row for row in subjects if row["average_score"] is not None)
    assert assessed["teacher_names"] and assessed["average_score"] == 91.0
    teacher = client.get("/dashboard", headers=headers["teacher"]).json()
    assert teacher["reviewed"] == 3
    assert teacher["group_averages"][0]["average_score"] == 91.0
    assert client.get("/subjects/progress", headers=headers["teacher"]).status_code == 403


def test_existing_sqlite_keeps_grades_on_additive_schema_update(engine):
    SubmissionReview.__table__.drop(engine)
    assert not inspect(engine).has_table("submissionreview")
    SQLModel.metadata.create_all(engine)
    assert inspect(engine).has_table("submissionreview")
    with Session(engine) as db:
        assert db.get(Grade, 1).score == 88


def test_registration_specific_errors_role_and_duplicate(client):
    base = {"email": "registered@study.local", "password": DEMO_PASSWORD, "name": "Сынақ қатысушысы", "group_id": 1}
    bad = client.post("/auth/register", json={**base, "password": "bad"})
    assert bad.status_code == 422
    assert bad.json()["detail"] == "Құпиясөз кемінде 12 таңбадан тұруы керек"
    assert bad.json()["fields"] == [
        {"path": ["body", "password"], "type": "value_error",
         "message": "Құпиясөз кемінде 12 таңбадан тұруы керек"}
    ]
    assert "bad" not in bad.text
    missing = client.post("/auth/register", json={key: value for key, value in base.items() if key != "group_id"})
    assert missing.status_code == 422
    assert "Оқу тобы" in missing.json()["detail"]
    wrong_group = client.post("/auth/register", json={**base, "group_id": 999999})
    assert wrong_group.status_code == 404 and "оқу тобы" in wrong_group.json()["detail"]
    created = client.post("/auth/register", json={**base, "role": "admin"})
    assert created.status_code == 201
    assert created.json()["role"] == "student"
    duplicate = client.post("/auth/register", json={**base, "email": base["email"].upper()})
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Бұл электрондық пошта тіркелген"
    signed_in = client.post("/auth/login", json={key: base[key] for key in ("email", "password")})
    assert signed_in.status_code == 200
    assert signed_in.json()["user"]["role"] == "student"
