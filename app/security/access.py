from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from app.database.db import db
from app.database.models import AuditLog, LoginSession, Notification, User, now

passwords = PasswordHasher()
bearer = HTTPBearer(auto_error=False)
Database = Annotated[Session, Depends(db)]


def digest(token):
    return sha256(token.encode()).hexdigest()


def verify(encoded, password):
    try:
        return passwords.verify(encoded, password)
    except VerificationError:
        return False


def issue(database, user):
    token = token_urlsafe(32)
    database.add(LoginSession(digest=digest(token), user_id=user.id, expires=now() + timedelta(hours=8)))
    return token


def current(database: Database, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is not None:
        session = database.get(LoginSession, digest(credentials.credentials))
        if session and session.expires > now():
            user = database.get(User, session.user_id)
            if user and user.active:
                return user
    raise HTTPException(401, "Жүйеге кіріңіз", headers={"WWW-Authenticate": "Bearer"})


Actor = Annotated[User, Depends(current)]


def audit(database, event, user=None):
    database.add(AuditLog(event=event, actor_id=user.id if user else None))


def notify(database, recipient_id, kind, title, message, target_page, related_id=None):
    if recipient_id is not None:
        database.add(Notification(
            recipient_id=recipient_id, kind=kind, title=title, message=message,
            target_page=target_page, related_id=related_id,
        ))


def require(user, *roles):
    if user.role not in roles:
        raise HTTPException(403, "Рұқсат жоқ")


def find(database, model, identifier):
    entity = database.get(model, identifier)
    if entity is None:
        raise HTTPException(404, "Жазба табылмады")
    return entity
