from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import update
from sqlmodel import select

from app.database.db import commit
from app.database.models import AuditLog, Notification, now
from app.security.access import Actor, Database

router = APIRouter(tags=["activity"])


@router.get("/notifications")
def notifications(database: Database, user: Actor, limit: int = Query(default=8, ge=1, le=50)):
    return database.exec(
        select(Notification)
        .where(Notification.recipient_id == user.id)
        .order_by(Notification.read_at.is_not(None), Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
    ).all()


@router.post("/notifications/read-all")
def read_all(database: Database, user: Actor):
    database.exec(
        update(Notification)
        .where(Notification.recipient_id == user.id, Notification.read_at.is_(None))
        .values(read_at=now())
    )
    commit(database)
    return {"status": "ok"}


@router.post("/notifications/{identifier}/read")
def mark_read(identifier: int, database: Database, user: Actor):
    item = database.exec(select(Notification).where(
        Notification.id == identifier, Notification.recipient_id == user.id,
    )).first()
    if item is None:
        raise HTTPException(404, "Хабарландыру табылмады")
    if item.read_at is None:
        item.read_at = now()
        commit(database)
    return item


@router.get("/activity/history")
def login_history(database: Database, user: Actor, limit: int = Query(default=8, ge=1, le=50)):
    return database.exec(
        select(AuditLog)
        .where(AuditLog.actor_id == user.id, AuditLog.event.in_(["login", "logout"]))
        .order_by(AuditLog.timestamp.desc(), AuditLog.id.desc())
        .limit(limit)
    ).all()
