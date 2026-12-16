"""FastAPI application for the SprintFlow HTTP API."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.database import Base, engine
from app.routers import jobs, projects, stories, tasks

OPENAPI_TAGS = [
    {
        "name": "projects",
        "description": "Create, read, update, and delete delivery projects.",
    },
    {
        "name": "user-stories",
        "description": "User stories that must belong to an existing project.",
    },
    {
        "name": "tasks",
        "description": "Tasks that must belong to an existing user story.",
    },
    {
        "name": "jobs",
        "description": "Persistent background job records: status, attempts, errors, and completion.",
    },
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create database tables when the API process starts."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    summary="Agile project API for projects, user stories, tasks, and background jobs.",
    version="0.1.0",
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)
app.include_router(projects.router)
app.include_router(stories.router)
app.include_router(tasks.router)
app.include_router(jobs.router)
