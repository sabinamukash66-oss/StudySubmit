from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.database.db import commit
from app.database.models import Group, LoginSession, User
from app.security.access import Actor, Database, audit, bearer, digest, find, issue, passwords, verify
from app.services.schemas import Login, Registration

router = APIRouter(prefix="/auth", tags=["auth"])
dummy_hash = passwords.hash("Unused-placeholder-password")


def profile(user):
    return user.model_dump(exclude={"password_hash"})


@router.get("/groups")
def groups(database: Database):
    return database.exec(select(Group).order_by(Group.name)).all()


@router.post("/register", status_code=201)
def register(payload: Registration, database: Database):
    find(database, Group, payload.group_id)
    user = User(**payload.model_dump(exclude={"password"}), password_hash=passwords.hash(payload.password))
    database.add(user)
    try:
        database.flush()
    except IntegrityError:
        database.rollback()
        raise HTTPException(409, "Бұл электрондық пошта тіркелген") from None
    audit(database, "account_registered", user)
    commit(database)
    database.refresh(user)
    return profile(user)


@router.post("/login")
def login(payload: Login, database: Database):
    account = database.exec(select(User.id, User.password_hash).where(User.email == payload.email)).first()
    database.rollback()  # Release the pooled connection during Argon2 verification.
    encoded = account.password_hash if account else dummy_hash
    valid = verify(encoded, payload.password)
    user = database.get(User, account.id) if account else None
    if not (valid and user and user.active and user.password_hash == encoded):
        audit(database, "login_denied", user)
        commit(database)
        raise HTTPException(401, "Электрондық пошта немесе құпиясөз қате")
    token = issue(database, user)
    audit(database, "login", user)
    commit(database)
    database.refresh(user)
    return {"access_token": token, "token_type": "bearer", "user": profile(user)}  # nosec B105 - protocol scheme label, no credential


@router.get("/me")
def me(user: Actor):
    return profile(user)


@router.delete("/session", status_code=204)
def logout(database: Database, user: Actor, credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    database.delete(database.get(LoginSession, digest(credentials.credentials)))
    audit(database, "logout", user)
    commit(database)
