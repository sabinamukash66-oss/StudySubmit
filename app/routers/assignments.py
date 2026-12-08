from datetime import timezone

from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app.database.db import commit
from app.database.models import Assignment, Group, Subject, User, now
from app.security.access import Actor, Database, audit, find, notify, require
from app.services.schemas import AssignmentInput, AssignmentPatch

router = APIRouter(prefix="/assignments", tags=["assignments"])


def scoped(query, user):
    if user.role == "student":
        return query.where(Assignment.group_id == user.group_id)
    if user.role == "teacher":
        return query.where(Assignment.teacher_id == user.id)
    return query


def display(item):
    return {**item.model_dump(), "deadline": item.deadline.replace(tzinfo=timezone.utc)}


@router.get("")
def listing(database: Database, user: Actor, search: str = "", subject_id: int | None = None):
    query = scoped(select(Assignment), user)
    if subject_id is not None:
        query = query.where(Assignment.subject_id == subject_id)
    items = database.exec(query.order_by(Assignment.deadline)).all()
    search = search.strip().casefold()
    return [display(item) for item in items if search in (item.title + " " + item.description).casefold()]


def check_assignment(database, payload):
    find(database, Subject, payload.subject_id)
    find(database, Group, payload.group_id)
    if payload.deadline <= now():
        raise HTTPException(400, "Тапсыру мерзімі болашақта болуы керек")


def notify_group(database, item, *, updated=False):
    students = database.exec(select(User).where(
        User.role == "student", User.active, User.group_id == item.group_id,
    )).all()
    kind = "assignment_updated" if updated else "assignment_posted"
    title = "Тапсырма жаңартылды" if updated else "Жаңа тапсырма жарияланды"
    for student in students:
        notify(database, student.id, kind, title, item.title, "Тапсырмалар", item.id)


@router.post("", status_code=201)
def create(payload: AssignmentInput, database: Database, user: Actor):
    require(user, "teacher")
    check_assignment(database, payload)
    item = Assignment(**payload.model_dump(), teacher_id=user.id)
    database.add(item)
    database.flush()
    notify_group(database, item)
    audit(database, "assignment_created", user)
    commit(database)
    database.refresh(item)
    return display(item)


def owned(database, user, identifier):
    require(user, "teacher")
    item = find(database, Assignment, identifier)
    if item.teacher_id != user.id:
        raise HTTPException(404, "Тапсырма табылмады")
    return item


@router.get("/{identifier}")
def read(identifier: int, database: Database, user: Actor):
    item = database.exec(scoped(select(Assignment).where(Assignment.id == identifier), user)).first()
    if item is None:
        raise HTTPException(404, "Тапсырма табылмады")
    return display(item)


@router.put("/{identifier}")
def update(identifier: int, payload: AssignmentInput, database: Database, user: Actor):
    item = owned(database, user, identifier)
    check_assignment(database, payload)
    if item.group_id != payload.group_id:
        from app.database.models import Submission
        if database.exec(select(Submission.id).where(Submission.assignment_id == item.id)).first():
            raise HTTPException(409, "Жұмыс жіберілген тапсырманың тобын өзгерту мүмкін емес")
    item.sqlmodel_update(payload.model_dump())
    database.flush()
    notify_group(database, item, updated=True)
    audit(database, "assignment_updated", user)
    commit(database)
    database.refresh(item)
    return display(item)


@router.patch("/{identifier}")
def partial_update(identifier: int, payload: AssignmentPatch, database: Database, user: Actor):
    item = owned(database, user, identifier)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(422, "Кемінде бір жарамды өзгеріс енгізіңіз")
    candidate = {
        "title": changes.get("title", item.title),
        "description": changes.get("description", item.description),
        "subject_id": changes.get("subject_id", item.subject_id),
        "group_id": changes.get("group_id", item.group_id),
        "deadline": changes.get("deadline", item.deadline),
    }
    if candidate["deadline"] <= now():
        raise HTTPException(400, "Тапсыру мерзімі болашақта болуы керек")
    find(database, Subject, candidate["subject_id"])
    find(database, Group, candidate["group_id"])
    if candidate["group_id"] != item.group_id:
        from app.database.models import Submission
        if database.exec(select(Submission.id).where(Submission.assignment_id == item.id)).first():
            raise HTTPException(409, "Жұмыс жіберілген тапсырманың тобын өзгерту мүмкін емес")
    item.sqlmodel_update(changes)
    database.flush()
    notify_group(database, item, updated=True)
    audit(database, "assignment_partially_updated", user)
    commit(database)
    database.refresh(item)
    return display(item)


@router.delete("/{identifier}", status_code=204)
def remove(identifier: int, database: Database, user: Actor):
    database.delete(owned(database, user, identifier))
    audit(database, "assignment_deleted", user)
    commit(database)
