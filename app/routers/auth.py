from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.database.db import commit
from app.database.models import Group, LoginSession, User, now
from app.security.access import Actor, Database, audit, bearer, digest, issue, passwords, verify
from app.services.schemas import Login, Registration

router = APIRouter(prefix="/auth", tags=["auth"])
dummy_hash = passwords.hash("Unused-placeholder-password")


def profile(user):
    return user.model_dump(exclude={"password_hash"})


@router.get("/groups")
def groups(database: Database):
    return database.exec(select(Group).order_by(Group.name)).all()


def create_account(database, payload, *, role="student", actor=None):
    group_id = payload.group_id if role == "student" else None
    if role == "student":
        if group_id is None:
            raise HTTPException(422, "Студентке оқу тобын таңдаңыз")
        if database.get(Group, group_id) is None:
            raise HTTPException(404, "Таңдалған оқу тобы табылмады")
    profile_fields = {
        name: getattr(payload, name, None)
        for name in ("institutional_id", "phone", "faculty", "specialty", "study_year",
                     "position", "academic_degree", "office")
    }
    user = User(email=payload.email, name=payload.name, group_id=group_id, role=role,
                password_hash=passwords.hash(payload.password), **profile_fields)
    database.add(user)
    try:
        database.flush()
    except IntegrityError:
        database.rollback()
        raise HTTPException(409, "Бұл электрондық пошта тіркелген") from None
    if not user.institutional_id:
        code = {"student": "ST", "teacher": "TC", "admin": "AD"}[role]
        user.institutional_id = f"{code}-{now().year}-{user.id:04d}"
    audit(database, "account_created" if actor else "account_registered", actor or user)
    result = profile(user)
    commit(database)
    return result


@router.post("/register", status_code=201)
def register(payload: Registration, database: Database):
    return create_account(database, payload)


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
    result = profile(user)
    commit(database)
    return {"access_token": token, "token_type": "bearer", "user": result}  # nosec B105 - protocol scheme label, no credential


@router.get("/me")
def me(user: Actor):
    return profile(user)


@router.delete("/session", status_code=204)
def logout(database: Database, user: Actor, credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    database.delete(database.get(LoginSession, digest(credentials.credentials)))
    audit(database, "logout", user)
    commit(database)
