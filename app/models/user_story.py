"""User story model. A story belongs to one project and owns tasks."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, TimestampMixin


class UserStory(TimestampMixin, Base):
    """A user story scoped to a single project."""

    __tablename__ = "user_stories"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="ck_user_stories_title_not_blank"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship(back_populates="stories")
    tasks: Mapped[list[Task]] = relationship(
        back_populates="user_story",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Task.id",
    )

    def __repr__(self) -> str:
        return f"UserStory(id={self.id!r}, project_id={self.project_id!r}, title={self.title!r})"
