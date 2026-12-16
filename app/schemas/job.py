"""Background job request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.job import JobStatus
from app.schemas.common import optional_text, required_text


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
    """Partial update for a job record. Omitted fields stay unchanged."""

    model_config = ConfigDict(extra="forbid")

    job_type: str | None = Field(default=None, max_length=100, description="Workflow name")
    status: JobStatus | None = Field(default=None, description="pending, processing, completed, or failed")
    attempt_count: int | None = Field(default=None, ge=0, description="Attempts already used")
    max_attempts: int | None = Field(default=None, ge=1, description="Maximum attempts allowed")
    last_error: str | None = Field(default=None, description="Most recent failure message. Send null to clear it.")
    completed_at: datetime | None = Field(default=None, description="When the job finished. Send null to clear it.")

    @field_validator("job_type")
    @classmethod
    def clean_job_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return required_text(value)

    @field_validator("last_error")
    @classmethod
    def clean_last_error(cls, value: str | None) -> str | None:
        return optional_text(value)


class JobRead(BaseModel):
    """Job record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_type: str
    status: JobStatus
    attempt_count: int
    max_attempts: int
    last_error: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
