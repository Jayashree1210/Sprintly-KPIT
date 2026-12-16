"""Shared router dependencies and persistence helpers."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db

DbSession = Annotated[Session, Depends(get_db)]


def get_or_404(db: Session, model: type, object_id: int, label: str):
    """Load one row by primary key or raise 404."""
    instance = db.get(model, object_id)
    if instance is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} not found")
    return instance


def commit_or_400(db: Session, instance):
    """Commit a change and refresh the instance. Constraint failures become HTTP 400."""
    try:
        db.add(instance)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The request violates a database constraint",
        ) from exc
    db.refresh(instance)
    return instance
