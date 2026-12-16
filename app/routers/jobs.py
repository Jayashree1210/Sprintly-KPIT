"""CRUD routes for persistent background jobs."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.models.job import Job, JobStatus
from app.routers.deps import DbSession, commit_or_400, get_or_404
from app.schemas.job import JobCreate, JobRead, JobUpdate
from app.services.jobs import create_job as create_job_record
from app.services.jobs import retry_failed_job

router = APIRouter(prefix="/jobs", tags=["jobs"])

JobId = Annotated[int, Path(ge=1, description="Job primary key")]
_SPRINT_HEALTH_JOB = "sprint_health_rollup"


@router.post(
    "",
    response_model=JobRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a job",
    description="Records a pending job. Status starts at pending and the attempt count starts at 0.",
    responses={422: {"description": "Job type is missing or max_attempts is less than 1"}},
)
def create_job(payload: JobCreate, db: DbSession) -> Job:
    return create_job_record(db, payload.job_type, payload.max_attempts)


@router.post(
    "/sprint-health-report",
    response_model=JobRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Enqueue a sprint health report",
    description="Creates a persistent sprint health rollup job for the current project data.",
)
def enqueue_sprint_health_report(db: DbSession) -> Job:
    return create_job_record(db, _SPRINT_HEALTH_JOB, 3)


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
        "Updates the retry limit for a pending job. Worker-controlled fields such as status, "
        "attempt count, error, and result cannot be changed through this endpoint."
    ),
    responses={
        404: {"description": "Job not found"},
        409: {"description": "Only pending jobs can be updated"},
        422: {"description": "The retry limit is less than the attempts already used"},
    },
)
def update_job(job_id: JobId, payload: JobUpdate, db: DbSession) -> Job:
    job = get_or_404(db, Job, job_id, "Job")
    if job.status != JobStatus.PENDING.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending jobs can be updated",
        )
    if payload.max_attempts is not None:
        if payload.max_attempts < job.attempt_count:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="max_attempts cannot be less than attempt_count",
            )
        job.max_attempts = payload.max_attempts
    return commit_or_400(db, job)


@router.post(
    "/{job_id}/retry",
    response_model=JobRead,
    summary="Retry a failed job",
    description="Resets a failed job to pending so the worker can run it again.",
    responses={404: {"description": "Job not found"}, 409: {"description": "Job is not failed"}},
)
def retry_job(job_id: JobId, db: DbSession) -> Job:
    job = get_or_404(db, Job, job_id, "Job")
    try:
        return retry_failed_job(db, job)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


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
