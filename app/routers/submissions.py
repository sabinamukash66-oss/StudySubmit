from pathlib import PurePosixPath
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Response, UploadFile
from sqlalchemy import case, func, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import aliased
from sqlmodel import select

from app.database.db import commit
from app.database.models import Assignment, Grade, Group, Subject, Submission, SubmissionReview, User, now
from app.security.access import Actor, Database, audit, find, notify, require
from app.services.schemas import GradeCriteria, GradeInput, ReviewInput, SubmissionStatus

router = APIRouter(prefix="/submissions", tags=["submissions"])
LIMIT = 10 * 1024 * 1024
OLE = bytes.fromhex("d0cf11e0a1b11ae1")
TYPES = {
    ".pdf": b"%PDF-", ".zip": b"PK", ".rar": b"Rar!\x1a\x07",
    ".docx": b"PK", ".xlsx": b"PK", ".pptx": b"PK",
    ".doc": OLE, ".xls": OLE, ".ppt": OLE,
}
CRITERIA = tuple(GradeCriteria.model_fields)
effective_status = func.coalesce(
    SubmissionReview.status,
    case((Grade.submission_id.is_not(None), "graded"), else_="submitted"),
)


def activity_for(user):
    query = (
        select(Submission.id, Submission.assignment_id, Assignment.group_id,
               effective_status.label("status"), Grade.score)
        .join(Assignment, Assignment.id == Submission.assignment_id)
        .outerjoin(Grade, Grade.submission_id == Submission.id)
        .outerjoin(SubmissionReview, SubmissionReview.submission_id == Submission.id)
    )
    if user.role == "student":
        return query.where(Submission.student_id == user.id)
    if user.role == "teacher":
        return query.where(Assignment.teacher_id == user.id)
    return query


def visible(database, user, identifier):
    row = database.exec(activity_for(user).where(Submission.id == identifier)).first()
    if row is None:
        raise HTTPException(404, "Жұмыс табылмады")
    return row


def present(row):
    result = dict(row._mapping)
    scores = {name: result.pop(name) for name in CRITERIA}
    reviewed_at = result.pop("review_updated")
    graded_at = result.pop("grade_updated")
    review_comment = result.pop("review_comment")
    result["max_score"] = 100
    result["criteria"] = scores if result["status"] == "graded" and scores["completion"] is not None else None
    if result["status"] == "graded":
        result["reviewed_at"] = graded_at
    else:
        result["score"] = None
        result["comment"] = review_comment or None
        result["reviewed_at"] = reviewed_at if result["status"] != "submitted" else None
    return result


@router.get("")
def listing(database: Database, user: Actor, subject_id: int | None = None, group_id: int | None = None,
            student_id: int | None = None, status: SubmissionStatus | None = None):
    student, teacher = aliased(User), aliased(User)
    query = (
        activity_for(user)
        .add_columns(Assignment.title, Assignment.subject_id, Subject.name.label("subject_name"),
                     Group.name.label("group_name"), Submission.student_id, student.name.label("student_name"),
                     teacher.name.label("teacher_name"), Submission.filename, Submission.submitted,
                     Grade.comment, Grade.updated.label("grade_updated"),
                     SubmissionReview.comment.label("review_comment"), SubmissionReview.updated.label("review_updated"),
                     *(getattr(SubmissionReview, field) for field in CRITERIA))
        .join(Subject, Subject.id == Assignment.subject_id)
        .join(Group, Group.id == Assignment.group_id)
        .join(student, student.id == Submission.student_id)
        .join(teacher, teacher.id == Assignment.teacher_id)
    )
    for column, value in ((Assignment.subject_id, subject_id), (Assignment.group_id, group_id),
                          (Submission.student_id, student_id), (effective_status, status)):
        if value is not None:
            query = query.where(column == value)
    return [present(row) for row in database.exec(query.order_by(Submission.submitted.desc(), Submission.id.desc()))]


@router.post("/{assignment_id}", status_code=201)
def submit(assignment_id: int, file: UploadFile, database: Database, user: Actor):
    require(user, "student")
    assignment = find(database, Assignment, assignment_id)
    if assignment.group_id != user.group_id:
        raise HTTPException(404, "Тапсырма табылмады")
    prior = database.exec(select(Submission.id, effective_status).outerjoin(
        Grade, Grade.submission_id == Submission.id,
    ).outerjoin(
        SubmissionReview, SubmissionReview.submission_id == Submission.id,
    ).where(Submission.assignment_id == assignment_id, Submission.student_id == user.id)).first()
    if prior is None and assignment.deadline <= now():
        raise HTTPException(400, "Тапсыру мерзімі аяқталды")
    if prior and prior[1] != "revision_required":
        raise HTTPException(409, "Жұмыс бұрын тапсырылған. Қайта жіберу үшін оқытушы оны қайтаруы керек")
    name = PurePosixPath((file.filename or "").replace("\\", "/")).name
    content = file.file.read(LIMIT + 1)
    if len(content) > LIMIT:
        raise HTTPException(413, "Файл 10 МБ-тан аспауы керек")
    signature = TYPES.get(PurePosixPath(name).suffix.lower())
    if len(name) > 180 or not name.isprintable() or not signature or not content.startswith(signature):
        raise HTTPException(400, "Файл пішімі рұқсат етілмеген немесе мазмұны сәйкес келмейді")
    instant = now()
    if prior:
        identifier = prior[0]
        changed = database.exec(update(SubmissionReview).where(
            SubmissionReview.submission_id == identifier, SubmissionReview.status == "revision_required",
        ).values(status="submitted", comment="", updated=instant, **dict.fromkeys(CRITERIA)))
        if changed.rowcount != 1:
            raise HTTPException(409, "Жұмыс күйі жаңарды. Бетті қайта ашыңыз")
        database.exec(update(Submission).where(Submission.id == identifier).values(
            filename=name, content=content, submitted=instant,
        ))
        notify(database, assignment.teacher_id, "submission_resubmitted", "Студент жұмысты қайта жіберді",
               f"{user.name}: {assignment.title}", "Жіберілген жұмыстар", identifier)
        audit(database, "submission_resubmitted", user)
    else:
        submission = Submission(assignment_id=assignment_id, student_id=user.id, filename=name, content=content)
        database.add(submission)
        database.flush()
        identifier = submission.id
        notify(database, assignment.teacher_id, "submission_created", "Студент жұмыс тапсырды",
               f"{user.name}: {assignment.title}", "Жіберілген жұмыстар", identifier)
        audit(database, "submission_created", user)
    commit(database)
    return {"id": identifier, "filename": name}


@router.get("/{identifier}/file")
def download(identifier: int, database: Database, user: Actor):
    visible(database, user, identifier)
    item = find(database, Submission, identifier)
    return Response(item.content, media_type="application/octet-stream", headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(item.filename, safe='')}",
        "Cache-Control": "no-store",
    })


def store_review(database, identifier, previous_status, status, comment, instant, criteria=None):
    values = {"status": status, "comment": comment, "updated": instant,
              **(criteria if criteria is not None else dict.fromkeys(CRITERIA))}
    statement = insert(SubmissionReview).values(submission_id=identifier, **values)
    changed = database.exec(statement.on_conflict_do_update(
        index_elements=["submission_id"], set_=values, where=SubmissionReview.status == previous_status,
    ))
    if changed.rowcount != 1:
        raise HTTPException(409, "Жұмыс күйі жаңарды. Бетті қайта ашыңыз")


@router.put("/{identifier}/review")
def review(identifier: int, payload: ReviewInput, database: Database, user: Actor):
    require(user, "teacher")
    row = visible(database, user, identifier)
    if payload.status == "in_review" and row.status not in {"submitted", "in_review"}:
        raise HTTPException(409, "Тексеруді бастау үшін студент жұмысты жіберуі керек")
    instant = now()
    store_review(database, identifier, row.status, payload.status, payload.comment, instant)
    event = "submission_review_started" if payload.status == "in_review" else "submission_returned"
    item = find(database, Submission, identifier)
    assignment = find(database, Assignment, row.assignment_id)
    title = "Оқытушы жұмысты тексеруге алды" if payload.status == "in_review" else "Жұмысты толықтыру қажет"
    message = f"{assignment.title}: {payload.comment}" if payload.comment else assignment.title
    notify(database, item.student_id, event, title, message, "Бағалар журналы", identifier)
    audit(database, event, user)
    commit(database)
    return {"status": payload.status, "comment": payload.comment, "reviewed_at": instant}


@router.put("/{identifier}/grade")
def grade(identifier: int, payload: GradeInput, database: Database, user: Actor):
    require(user, "teacher")
    row = visible(database, user, identifier)
    if row.status == "revision_required":
        raise HTTPException(409, "Баға қою үшін студент түзетілген жұмысты жіберуі керек")
    criteria = payload.criteria.model_dump() if payload.criteria else None
    score = payload.criteria.total if payload.criteria else payload.score
    instant = now()
    values = {"score": score, "comment": payload.comment}
    statement = insert(Grade).values(**values, submission_id=identifier, teacher_id=user.id, updated=instant)
    store_review(database, identifier, row.status, "graded", payload.comment, instant, criteria)
    database.exec(statement.on_conflict_do_update(index_elements=["submission_id"], set_={**values, "updated": instant}))
    item = find(database, Submission, identifier)
    assignment = find(database, Assignment, row.assignment_id)
    notify(database, item.student_id, "submission_graded", "Оқытушы жұмысты бағалады",
           f"{assignment.title}: {score}/100 балл. {payload.comment}".strip(),
           "Бағалар журналы", identifier)
    audit(database, "submission_graded", user)
    commit(database)
    return {**values, "criteria": criteria, "status": "graded", "reviewed_at": instant}
