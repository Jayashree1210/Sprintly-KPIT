"""Persistence operations for background jobs."""

import logging
from datetime import datetime
from typing import Any

from sqlalchemy import and_, case, distinct, func, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import SessionLocal, utcnow
from app.models.job import Job, JobStatus
from app.models.project import Project
from app.models.task import Task
from app.models.user_story import UserStory

logger = logging.getLogger(__name__)

SPRINT_HEALTH_JOB_TYPE = "sprint_health_rollup"


def create_job(db: Session, job_type: str, max_attempts: int = 3) -> Job:
    """Persist a pending job and return its database record."""
    job = Job(
        job_type=job_type,
        status=JobStatus.PENDING.value,
        max_attempts=max_attempts,
    )
    db.add(job)
    try:
        db.commit()
        db.refresh(job)
    except IntegrityError:
        db.rollback()
        raise
    logger.info("Created job %s (%s)", job.id, job.job_type)
    return job


def claim_next_job() -> int | None:
    """Atomically claim the oldest pending sprint health job."""
    with SessionLocal() as db:
        job_id = (
            db.query(Job.id)
            .filter(
                Job.job_type == SPRINT_HEALTH_JOB_TYPE,
                Job.status == JobStatus.PENDING.value,
                Job.attempt_count < Job.max_attempts,
            )
            .order_by(Job.id)
            .limit(1)
            .scalar()
        )
        if job_id is None:
            return None

        result = db.execute(
            update(Job)
            .where(
                Job.id == job_id,
                Job.job_type == SPRINT_HEALTH_JOB_TYPE,
                Job.status == JobStatus.PENDING.value,
                Job.attempt_count < Job.max_attempts,
            )
            .values(
                status=JobStatus.PROCESSING.value,
                attempt_count=Job.attempt_count + 1,
                last_error=None,
                result=None,
                completed_at=None,
                updated_at=utcnow(),
            )
        )
        db.commit()
        if result.rowcount != 1:
            return None
        logger.info("Claimed sprint health job %s", job_id)
        return job_id


def process_claimed_job(job_id: int) -> None:
    """Generate the report and persist completion, or record a retryable failure."""
    try:
        with SessionLocal() as db:
            job = db.get(Job, job_id)
            if job is None:
                raise LookupError(f"Job {job_id} no longer exists")
            if job.status != JobStatus.PROCESSING.value:
                raise ValueError(f"Job {job_id} is not in processing state")
            if job.job_type != SPRINT_HEALTH_JOB_TYPE:
                raise ValueError(f"Unsupported background job type: {job.job_type}")

            job.result = _build_sprint_health_report(db)
            job.status = JobStatus.COMPLETED.value
            job.completed_at = utcnow()
            db.commit()
        logger.info("Completed sprint health job %s", job_id)
    except Exception as exc:
        logger.exception("Sprint health job %s failed", job_id)
        record_job_failure(job_id, exc)


def record_job_failure(job_id: int, error: Exception) -> Job:
    """Persist an error and either return the job to pending or mark it failed."""
    with SessionLocal() as db:
        job = db.get(Job, job_id)
        if job is None:
            raise LookupError(f"Cannot record failure: job {job_id} no longer exists")

        job.last_error = str(error) or type(error).__name__
        if job.attempt_count < job.max_attempts:
            job.status = JobStatus.PENDING.value
            job.completed_at = None
            logger.warning(
                "Job %s failed on attempt %s/%s; it will be retried: %s",
                job_id,
                job.attempt_count,
                job.max_attempts,
                job.last_error,
            )
        else:
            job.status = JobStatus.FAILED.value
            job.completed_at = utcnow()
            logger.error(
                "Job %s permanently failed after %s attempts: %s",
                job_id,
                job.attempt_count,
                job.last_error,
            )
        job.updated_at = utcnow()
        db.commit()
        db.refresh(job)
        return job


def retry_failed_job(db: Session, job: Job) -> Job:
    """Reset a failed job so it receives a fresh attempt budget."""
    if job.status != JobStatus.FAILED.value:
        raise ValueError("Only failed jobs can be retried")

    job.status = JobStatus.PENDING.value
    job.attempt_count = 0
    job.last_error = None
    job.result = None
    job.completed_at = None
    job.updated_at = utcnow()
    try:
        db.commit()
        db.refresh(job)
    except IntegrityError:
        db.rollback()
        raise
    logger.info("Manually retried job %s", job.id)
    return job


def _build_sprint_health_report(db: Session) -> dict[str, Any]:
    """Summarize project scope and flag stories without actionable tasks."""
    rows = (
        db.query(
            Project.id.label("project_id"),
            Project.name.label("project_name"),
            func.count(distinct(UserStory.id)).label("user_stories"),
            func.count(distinct(Task.id)).label("tasks"),
            func.count(
                distinct(
                    case(
                        (
                            and_(UserStory.id.is_not(None), Task.id.is_(None)),
                            UserStory.id,
                        )
                    )
                )
            ).label("stories_without_tasks"),
        )
        .outerjoin(UserStory, UserStory.project_id == Project.id)
        .outerjoin(Task, Task.user_story_id == UserStory.id)
        .group_by(Project.id, Project.name)
        .order_by(Project.id)
        .all()
    )
    projects = [
        {
            "project_id": row.project_id,
            "project_name": row.project_name,
            "user_stories": row.user_stories,
            "tasks": row.tasks,
            "stories_without_tasks": row.stories_without_tasks,
        }
        for row in rows
    ]
    totals = {
        "projects": len(projects),
        "user_stories": sum(project["user_stories"] for project in projects),
        "tasks": sum(project["tasks"] for project in projects),
        "stories_without_tasks": sum(
            project["stories_without_tasks"] for project in projects
        ),
        "projects_without_stories": sum(
            project["user_stories"] == 0 for project in projects
        ),
    }

    observations: list[str] = []
    if totals["projects"] == 0:
        observations.append("No projects have been created yet.")
    if totals["projects_without_stories"]:
        count = totals["projects_without_stories"]
        observations.append(
            f"{count} project{'s' if count != 1 else ''} have no user stories."
        )
    if totals["stories_without_tasks"]:
        count = totals["stories_without_tasks"]
        observations.append(
            f"{count} user stor{'y' if count == 1 else 'ies'} "
            f"{'has' if count == 1 else 'have'} no tasks."
        )
    if not observations:
        observations.append(
            "Every recorded project has stories and every story has tasks; "
            "this report measures structure, not task completion."
        )

    generated_at: datetime = utcnow()
    project_label = "project" if totals["projects"] == 1 else "projects"
    story_label = "story" if totals["user_stories"] == 1 else "stories"
    task_label = "task" if totals["tasks"] == 1 else "tasks"
    return {
        "generated_at": generated_at.isoformat(),
        "summary": (
            f"{totals['projects']} {project_label}, "
            f"{totals['user_stories']} user {story_label}, "
            f"and {totals['tasks']} {task_label} are recorded."
        ),
        "totals": totals,
        "average_tasks_per_story": round(
            totals["tasks"] / totals["user_stories"], 2
        )
        if totals["user_stories"]
        else 0,
        "observations": observations,
        "projects": projects,
    }
