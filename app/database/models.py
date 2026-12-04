from datetime import datetime, timezone

from sqlalchemy import Column, LargeBinary, UniqueConstraint
from sqlmodel import Field, SQLModel


def now():
    return datetime.now(timezone.utc)


class Group(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True, max_length=100)


class Subject(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True, max_length=100)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=254)
    name: str
    password_hash: str
    role: str = Field(default="student", index=True)
    group_id: int | None = Field(default=None, foreign_key="group.id")
    active: bool = True


class LoginSession(SQLModel, table=True):
    digest: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE", index=True)
    expires: datetime


class Assignment(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    description: str
    subject_id: int = Field(foreign_key="subject.id")
    group_id: int = Field(foreign_key="group.id", index=True)
    teacher_id: int = Field(foreign_key="user.id", index=True)
    deadline: datetime


class Submission(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("assignment_id", "student_id"),)
    id: int | None = Field(default=None, primary_key=True)
    assignment_id: int = Field(foreign_key="assignment.id", index=True)
    student_id: int = Field(foreign_key="user.id", index=True)
    filename: str
    content: bytes = Field(sa_column=Column(LargeBinary, nullable=False))
    submitted: datetime = Field(default_factory=now)


class Grade(SQLModel, table=True):
    submission_id: int = Field(primary_key=True, foreign_key="submission.id")
    teacher_id: int = Field(foreign_key="user.id")
    score: int
    comment: str
    updated: datetime = Field(default_factory=now)


class SubmissionReview(SQLModel, table=True):
    submission_id: int = Field(primary_key=True, foreign_key="submission.id")
    status: str
    comment: str = ""
    updated: datetime = Field(default_factory=now)
    completion: int | None = None
    accuracy: int | None = None
    quality: int | None = None
    timeliness: int | None = None


class AuditLog(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    actor_id: int | None = None
    event: str
    timestamp: datetime = Field(default_factory=now)
