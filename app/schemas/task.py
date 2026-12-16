"""Task request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import optional_text, required_text


class TaskCreate(BaseModel):
    """Fields required to create a task. The user story comes from the URL."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200, description="Task title", examples=["Add reset form"])
    description: str | None = Field(default=None, description="Implementation notes")

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return required_text(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return optional_text(value)


class TaskUpdate(TaskCreate):
    """Replace a task. Provide user_story_id only when moving it to another story."""

    user_story_id: int | None = Field(
        default=None,
        ge=1,
        description="Destination user story. Omit to keep the current story.",
    )


class TaskRead(BaseModel):
    """Task record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_story_id: int
    title: str
    description: str | None
    created_at: datetime
    updated_at: datetime
