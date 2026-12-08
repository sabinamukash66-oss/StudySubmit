from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, field_validator, model_validator, Field

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
Role = Literal["student", "teacher", "admin"]
InstitutionalId = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=40)]
Phone = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=32)]
ProfileText = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=160)]
Office = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=60)]
StudyYear = Annotated[int | None, Field(ge=1, le=7)]


class UserProfileFields(BaseModel):
    institutional_id: InstitutionalId = None
    phone: Phone = None
    faculty: ProfileText = None
    specialty: ProfileText = None
    study_year: StudyYear = None
    position: ProfileText = None
    academic_degree: ProfileText = None
    office: Office = None


class Login(BaseModel):
    email: Email
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class Registration(Login, UserProfileFields):
    name: Name
    group_id: int

    @field_validator("password")
    @classmethod
    def strong_password(cls, password):
        if len(password) < 12:
            raise ValueError("Құпиясөз кемінде 12 таңбадан тұруы керек")
        if len(set(password)) < 6:
            raise ValueError("Құпиясөзде кемінде 6 түрлі таңба болуы керек")
        if not any(char.isalpha() for char in password) or not any(
            char.isdigit() or not char.isalnum() and not char.isspace() for char in password
        ):
            raise ValueError("Құпиясөзге әріп пен сан немесе арнайы таңба қосыңыз")
        return password


class AccountCreate(Registration):
    role: Role
    group_id: int | None = None


class AccountUpdate(UserProfileFields):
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


class AssignmentPatch(BaseModel):
    title: Name | None = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=5000)] | None = None
    subject_id: int | None = Field(default=None, gt=0)
    group_id: int | None = Field(default=None, gt=0)
    deadline: datetime | None = None

    @field_validator("deadline")
    @classmethod
    def patch_deadline_utc(cls, value):
        if value is not None:
            if value.tzinfo is None:
                raise ValueError("Уақыт белдеуін көрсетіңіз")
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode="after")
    def at_least_one_change(self):
        if not self.model_fields_set or all(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Кемінде бір өзгертілетін өрісті көрсетіңіз")
        return self


Comment = Annotated[str, StringConstraints(strip_whitespace=True, max_length=3000)]
SubmissionStatus = Literal["submitted", "in_review", "graded", "revision_required"]


class GradeCriteria(BaseModel):
    completion: int = Field(ge=0, le=40, strict=True)
    accuracy: int = Field(ge=0, le=30, strict=True)
    quality: int = Field(ge=0, le=20, strict=True)
    timeliness: int = Field(ge=0, le=10, strict=True)

    @property
    def total(self) -> int:
        return self.completion + self.accuracy + self.quality + self.timeliness


class GradeInput(BaseModel):
    score: int | None = Field(default=None, ge=0, le=100, strict=True)
    criteria: GradeCriteria | None = None
    comment: Comment = ""

    @model_validator(mode="after")
    def choose_grading_method(self):
        if (self.score is None) == (self.criteria is None):
            raise ValueError("Жалпы балды немесе төрт критерийдің балын енгізіңіз")
        return self


class ReviewInput(BaseModel):
    status: Literal["in_review", "revision_required"]
    comment: Comment = ""

    @model_validator(mode="after")
    def explain_revision(self):
        if self.status == "revision_required" and not self.comment:
            raise ValueError("Қайта орындау себебін түсіндіріңіз")
        return self
