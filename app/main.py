"""FastAPI application for the SprintFlow HTTP API."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.database import initialize_database
from app.routers import jobs, projects, stories, tasks
from app.workers.background import run_worker

logger = logging.getLogger(__name__)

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
        "description": "Persistent background jobs, report results, and retries.",
    },
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize storage and run the persistent worker with the API lifecycle."""
    initialize_database()
    stop_event = asyncio.Event()
    worker_task = asyncio.create_task(run_worker(stop_event), name="sprintflow-job-worker")
    logger.info("SprintFlow background worker started")
    try:
        yield
    finally:
        stop_event.set()
        await worker_task
        logger.info("SprintFlow background worker stopped")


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
