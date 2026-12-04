from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, field_validator, Field

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
Role = Literal["student", "teacher", "admin"]


class Login(BaseModel):
    email: Email
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class Registration(Login):
    name: Name
    group_id: int

    @field_validator("password")
    @classmethod
    def strong_password(cls, password):
        if len(password) < 12 or len(set(password)) < 6 or password.isalpha() or password.isdigit():
            raise ValueError("Кемінде 12 таңба, әріптер және сандар не арнайы таңбалар қажет")
        return password


class AccountCreate(Registration):
    role: Role
    group_id: int | None = None


class AccountUpdate(BaseModel):
    name: Name
    role: Role
    group_id: int | None = None
    active: bool = True


class CatalogInput(BaseModel):
    name: Name


class AssignmentInput(BaseModel):
    title: Name
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=5000)]
    subject_id: int
    group_id: int
    deadline: datetime

    @field_validator("deadline")
    @classmethod
    def utc(cls, value):
        if value.tzinfo is None:
            raise ValueError("Уақыт белдеуін көрсетіңіз")
        return value.astimezone(timezone.utc)


class GradeInput(BaseModel):
    score: int = Field(ge=0, le=100, strict=True)
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=3000)] = ""
