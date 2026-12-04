from pathlib import PurePosixPath
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Response, UploadFile
from sqlalchemy.dialects.sqlite import insert
from sqlmodel import select

from app.database.db import commit
from app.database.models import Assignment, Grade, Submission, now
from app.security.access import Actor, Database, audit, find, require
from app.services.schemas import GradeInput

router = APIRouter(prefix="/submissions", tags=["submissions"])
LIMIT = 10 * 1024 * 1024
OLE = bytes.fromhex("d0cf11e0a1b11ae1")
TYPES = {
    ".pdf": b"%PDF-", ".zip": b"PK", ".rar": b"Rar!\x1a\x07",
    ".docx": b"PK", ".xlsx": b"PK", ".pptx": b"PK",
    ".doc": OLE, ".xls": OLE, ".ppt": OLE,
}


def query_for(user):
    query = (
        select(Submission.id, Submission.assignment_id, Assignment.title, Submission.student_id,
               Submission.filename, Submission.submitted, Grade.score, Grade.comment)
        .join(Assignment, Assignment.id == Submission.assignment_id)
        .outerjoin(Grade, Grade.submission_id == Submission.id)
    )
    if user.role == "student":
        return query.where(Submission.student_id == user.id)
    if user.role == "teacher":
        return query.where(Assignment.teacher_id == user.id)
    return query


def visible(database, user, identifier):
    row = database.exec(query_for(user).where(Submission.id == identifier)).first()
    if row is None:
        raise HTTPException(404, "Жұмыс табылмады")
    return row


@router.get("")
def listing(database: Database, user: Actor):
    return [dict(row._mapping) for row in database.exec(query_for(user).order_by(Submission.submitted.desc()))]


@router.post("/{assignment_id}", status_code=201)
def submit(assignment_id: int, file: UploadFile, database: Database, user: Actor):
    require(user, "student")
    assignment = find(database, Assignment, assignment_id)
    if assignment.group_id != user.group_id:
        raise HTTPException(404, "Тапсырма табылмады")
    if assignment.deadline <= now():
        raise HTTPException(400, "Тапсыру мерзімі аяқталды")
    name = PurePosixPath((file.filename or "").replace("\\", "/")).name
    content = file.file.read(LIMIT + 1)
    if len(content) > LIMIT:
        raise HTTPException(413, "Файл 10 МБ-тан аспауы керек")
    signature = TYPES.get(PurePosixPath(name).suffix.lower())
    if len(name) > 180 or not name.isprintable() or not signature or not content.startswith(signature):
        raise HTTPException(400, "Файл пішімі рұқсат етілмеген немесе мазмұны сәйкес келмейді")
    submission = Submission(assignment_id=assignment_id, student_id=user.id, filename=name, content=content)
    database.add(submission)
    audit(database, "submission_created", user)
    commit(database)
    return {"id": submission.id, "filename": name}


@router.get("/{identifier}/file")
def download(identifier: int, database: Database, user: Actor):
    visible(database, user, identifier)
    item = find(database, Submission, identifier)
    return Response(item.content, media_type="application/octet-stream", headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(item.filename, safe='')}",
        "Cache-Control": "no-store",
    })


@router.put("/{identifier}/grade")
def grade(identifier: int, payload: GradeInput, database: Database, user: Actor):
    require(user, "teacher")
    visible(database, user, identifier)
    values = payload.model_dump()
    statement = insert(Grade).values(**values, submission_id=identifier, teacher_id=user.id, updated=now())
    database.exec(statement.on_conflict_do_update(index_elements=["submission_id"], set_={**values, "updated": now()}))
    audit(database, "submission_graded", user)
    commit(database)
    return values
