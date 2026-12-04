from datetime import timedelta

from fastapi import APIRouter, HTTPException
from sqlmodel import select, func

from app.database.db import commit
from app.database.models import Assignment, AuditLog, Group, Subject, User, now
from app.routers.assignments import scoped
from app.routers.auth import create_account, profile
from app.routers.submissions import activity_for
from app.security.access import Actor, Database, audit, find, require
from app.services.schemas import AccountCreate, AccountUpdate, CatalogInput

router = APIRouter(tags=["administration"])
CATALOG = {"groups": Group, "subjects": Subject}


@router.get("/users")
def users(database: Database, user: Actor):
    require(user, "admin")
    return [profile(account) for account in database.exec(select(User).order_by(User.name))]


@router.post("/users", status_code=201)
def add_user(payload: AccountCreate, database: Database, user: Actor):
    require(user, "admin")
    return create_account(database, payload, role=payload.role, actor=user)


@router.delete("/users/{identifier}", status_code=204)
def remove_user(identifier: int, database: Database, user: Actor):
    require(user, "admin")
    if user.id == identifier:
        raise HTTPException(400, "Өз тіркелгіңізді жоя алмайсыз")
    database.delete(find(database, User, identifier))
    audit(database, "account_deleted", user)
    commit(database)


@router.put("/users/{identifier}")
def edit_user(identifier: int, payload: AccountUpdate, database: Database, user: Actor):
    require(user, "admin")
    account = find(database, User, identifier)
    if user.id == identifier and (not payload.active or payload.role != "admin"):
        raise HTTPException(400, "Өз әкімші рөліңізді алып тастай алмайсыз")
    if payload.role == "student":
        find(database, Group, payload.group_id)
    account.sqlmodel_update({**payload.model_dump(), "group_id": payload.group_id if payload.role == "student" else None})
    audit(database, "account_updated", user)
    commit(database)
    database.refresh(account)
    return profile(account)


def catalog_model(kind):
    model = CATALOG.get(kind)
    if model is None:
        raise HTTPException(404, "Анықтамалық табылмады")
    return model


@router.get("/catalog/{kind}")
def catalog(kind: str, database: Database, user: Actor):
    return database.exec(select(catalog_model(kind)).order_by(catalog_model(kind).name)).all()


@router.post("/catalog/{kind}", status_code=201)
def add_catalog(kind: str, payload: CatalogInput, database: Database, user: Actor):
    require(user, "admin")
    entry = catalog_model(kind)(name=payload.name)
    database.add(entry)
    audit(database, "catalog_created", user)
    commit(database)
    database.refresh(entry)
    return entry


@router.put("/catalog/{kind}/{identifier}")
def edit_catalog(kind: str, identifier: int, payload: CatalogInput, database: Database, user: Actor):
    require(user, "admin")
    entry = find(database, catalog_model(kind), identifier)
    entry.name = payload.name
    audit(database, "catalog_updated", user)
    commit(database)
    database.refresh(entry)
    return entry


@router.delete("/catalog/{kind}/{identifier}", status_code=204)
def delete_catalog(kind: str, identifier: int, database: Database, user: Actor):
    require(user, "admin")
    database.delete(find(database, catalog_model(kind), identifier))
    audit(database, "catalog_deleted", user)
    commit(database)


@router.get("/audit")
def logs(database: Database, user: Actor):
    require(user, "admin")
    return database.exec(select(AuditLog).order_by(AuditLog.id.desc()).limit(100)).all()


@router.get("/dashboard")
def dashboard(database: Database, user: Actor):
    assignments = database.exec(scoped(select(Assignment), user)).all()
    submissions = database.exec(activity_for(user)).all()
    scores = [row.score for row in submissions if row.status == "graded" and row.score is not None]
    pending = sum(row.status in {"submitted", "in_review"} for row in submissions)
    instant = now()
    result = {
        "assignments": len(assignments), "submissions": len(submissions),
        "pending": pending, "reviewed": len(scores),
        "active": sum(item.deadline > instant for item in assignments),
        "due_soon": sum(instant < item.deadline <= instant + timedelta(days=7) for item in assignments),
        "average": round(sum(scores) / len(scores), 1) if scores else None,
    }
    if user.role == "student":
        completed = {row.assignment_id for row in submissions if row.status != "revision_required"}
        result["completed"] = sum(item.id in completed for item in assignments)
        result["overdue"] = sum(item.deadline <= instant and item.id not in completed for item in assignments)
        result["progress_percentage"] = round(100 * result["completed"] / len(assignments), 1) if assignments else 0
    if user.role == "teacher":
        groups = {item.group_id for item in assignments}
        result["students"] = database.exec(select(func.count()).select_from(User).where(
            User.role == "student", User.active, User.group_id.in_(groups))).one()
        grade_groups = {group.id: {"group_id": group.id, "group_name": group.name, "scores": []}
                        for group in database.exec(select(Group).where(Group.id.in_(groups)).order_by(Group.name))}
        for row in submissions:
            if row.status == "graded" and row.score is not None:
                grade_groups[row.group_id]["scores"].append(row.score)
        for group in grade_groups.values():
            group_scores = group.pop("scores")
            group["reviewed"] = len(group_scores)
            group["average_score"] = round(sum(group_scores) / len(group_scores), 1) if group_scores else None
        result["group_averages"] = list(grade_groups.values())
    if user.role == "admin":
        roles = dict(database.exec(select(User.role, func.count()).group_by(User.role)).all())
        result.update(users=sum(roles.values()), students=roles.get("student", 0), teachers=roles.get("teacher", 0))
    return result
