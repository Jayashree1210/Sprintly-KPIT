"""Project request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import optional_text, required_text


class ProjectCreate(BaseModel):
    """Fields required to create or replace a project."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200, description="Project name", examples=["Payments modernization"])
    description: str | None = Field(default=None, description="Optional project summary")

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return required_text(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return optional_text(value)


class ProjectRead(BaseModel):
    """Project record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
