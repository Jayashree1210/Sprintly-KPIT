"""CRUD routes for persistent background jobs."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.database import utcnow
from app.models.job import Job, JobStatus
from app.routers.deps import DbSession, commit_or_400, get_or_404
from app.schemas.job import JobCreate, JobRead, JobUpdate

router = APIRouter(prefix="/jobs", tags=["jobs"])

JobId = Annotated[int, Path(ge=1, description="Job primary key")]
_FINISHED = {JobStatus.COMPLETED.value, JobStatus.FAILED.value}


@router.post(
    "",
    response_model=JobRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a job",
    description="Records a pending job. Status starts at pending and the attempt count starts at 0.",
    responses={422: {"description": "Job type is missing or max_attempts is less than 1"}},
)
def create_job(payload: JobCreate, db: DbSession) -> Job:
    job = Job(job_type=payload.job_type, max_attempts=payload.max_attempts, status=JobStatus.PENDING.value)
    return commit_or_400(db, job)


@router.get(
    "",
    response_model=list[JobRead],
    summary="List jobs",
    description="Returns every background job, oldest first.",
)
def list_jobs(db: DbSession) -> list[Job]:
    return db.query(Job).order_by(Job.id).all()


@router.get(
    "/{job_id}",
    response_model=JobRead,
    summary="Get a job",
    description="Returns one job, including status, attempts, last error, and completion time.",
    responses={404: {"description": "Job not found"}},
)
def get_job(job_id: JobId, db: DbSession) -> Job:
    return get_or_404(db, Job, job_id, "Job")


@router.put(
    "/{job_id}",
    response_model=JobRead,
    summary="Update a job",
    description=(
        "Updates only the fields included in the body. Status must be pending, processing, "
        "completed, or failed. attempt_count cannot exceed max_attempts. "
        "A completed or failed job with no completion time receives the current UTC time. "
        "Returning a job to pending or processing clears its completion time."
    ),
    responses={
        404: {"description": "Job not found"},
        422: {"description": "Status, attempts, or job type is invalid"},
    },
)
def update_job(job_id: JobId, payload: JobUpdate, db: DbSession) -> Job:
    job = get_or_404(db, Job, job_id, "Job")
    fields = payload.model_fields_set

    if "job_type" in fields and payload.job_type is not None:
        job.job_type = payload.job_type
    if "attempt_count" in fields and payload.attempt_count is not None:
        job.attempt_count = payload.attempt_count
    if "max_attempts" in fields and payload.max_attempts is not None:
        job.max_attempts = payload.max_attempts
    if job.attempt_count > job.max_attempts:
        raise HTTPException(
            status_code=422,
            detail="attempt_count cannot exceed max_attempts",
        )
    if "last_error" in fields:
        job.last_error = payload.last_error
    if "status" in fields and payload.status is not None:
        job.status = payload.status.value
    if "completed_at" in fields:
        job.completed_at = payload.completed_at

    if job.status in _FINISHED and job.completed_at is None:
        job.completed_at = utcnow()
    elif job.status not in _FINISHED and "completed_at" not in fields:
        job.completed_at = None

    return commit_or_400(db, job)


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a job",
    description="Deletes one job record. This does not run or retry the workflow.",
    responses={404: {"description": "Job not found"}},
)
def delete_job(job_id: JobId, db: DbSession) -> None:
    job = get_or_404(db, Job, job_id, "Job")
    db.delete(job)
    db.commit()
