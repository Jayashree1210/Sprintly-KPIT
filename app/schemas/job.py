"""Background job request and response schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.job import JobStatus
from app.schemas.common import required_text


class JobCreate(BaseModel):
    """Fields accepted when recording a new background job."""

    model_config = ConfigDict(extra="forbid")

    job_type: str = Field(
        min_length=1,
        max_length=100,
        description="Workflow name, such as sprint_health_rollup",
        examples=["sprint_health_rollup"],
    )
    max_attempts: int = Field(default=3, ge=1, description="How many attempts are allowed")

    @field_validator("job_type")
    @classmethod
    def clean_job_type(cls, value: str) -> str:
        return required_text(value)


class JobUpdate(BaseModel):
    """Fields that users may safely change on a pending job."""

    model_config = ConfigDict(extra="forbid")

    max_attempts: int | None = Field(default=None, ge=1, description="Maximum attempts allowed")


class JobRead(BaseModel):
    """Job record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_type: str
    status: JobStatus
    attempt_count: int
    max_attempts: int
    last_error: str | None
    result: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
