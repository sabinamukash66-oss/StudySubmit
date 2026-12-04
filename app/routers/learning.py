from fastapi import APIRouter
from sqlmodel import select

from app.database.models import Assignment, Subject, User
from app.routers.submissions import activity_for, listing
from app.security.access import Actor, Database, require
from app.services.schemas import SubmissionStatus

router = APIRouter(tags=["learning"])


@router.get("/grades")
def journal(database: Database, user: Actor, subject_id: int | None = None, group_id: int | None = None,
            student_id: int | None = None, status: SubmissionStatus | None = None):
    return listing(database, user, subject_id, group_id, student_id, status)


@router.get("/subjects/progress")
def subject_progress(database: Database, user: Actor):
    require(user, "student")
    assignments = database.exec(
        select(Assignment.id, Subject.id.label("subject_id"), Subject.name.label("subject_name"),
               User.name.label("teacher_name"))
        .join(Subject, Subject.id == Assignment.subject_id)
        .join(User, User.id == Assignment.teacher_id)
        .where(Assignment.group_id == user.group_id)
        .order_by(Subject.name)
    )
    submissions = {row.assignment_id: row for row in database.exec(activity_for(user))}
    groups = {}
    for item in assignments:
        if item.subject_id not in groups:
            groups[item.subject_id] = {"subject_id": item.subject_id, "subject_name": item.subject_name,
                                      "teachers": set(), "assignment_count": 0, "completed_count": 0, "scores": []}
        subject = groups[item.subject_id]
        subject["teachers"].add(item.teacher_name)
        subject["assignment_count"] += 1
        submission = submissions.get(item.id)
        if submission and submission.status != "revision_required":
            subject["completed_count"] += 1
            if submission.status == "graded" and submission.score is not None:
                subject["scores"].append(submission.score)
    for subject in groups.values():
        subject["teacher_names"] = sorted(subject.pop("teachers"))
        scores = subject.pop("scores")
        subject["average_score"] = round(sum(scores) / len(scores), 1) if scores else None
        subject["progress_percentage"] = round(100 * subject["completed_count"] / subject["assignment_count"], 1)
    return list(groups.values())
