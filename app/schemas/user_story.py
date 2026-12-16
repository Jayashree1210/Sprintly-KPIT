"""User story request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import optional_text, required_text


class UserStoryCreate(BaseModel):
    """Fields required to create a user story. The project comes from the URL."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200, description="Story title", examples=["Reset a password"])
    description: str | None = Field(default=None, description="Story narrative or acceptance notes")

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return required_text(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return optional_text(value)


class UserStoryUpdate(UserStoryCreate):
    """Replace a story. Provide project_id only when moving it to another project."""

    project_id: int | None = Field(
        default=None,
        ge=1,
        description="Destination project. Omit to keep the current project.",
    )


class UserStoryRead(BaseModel):
    """User story record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str | None
    created_at: datetime
    updated_at: datetime
