"""FastAPI application for the SprintFlow HTTP API."""

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func

from app.config import settings
from app.database import initialize_database
from app.models.job import Job
from app.models.project import Project
from app.models.task import Task
from app.models.user_story import UserStory
from app.routers import jobs, projects, stories, tasks
from app.routers.deps import DbSession
from app.workers.background import run_worker

logger = logging.getLogger(__name__)
APP_DIRECTORY = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(APP_DIRECTORY / "templates"))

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


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )
    return response


app.mount(
    "/static",
    StaticFiles(directory=str(APP_DIRECTORY / "static")),
    name="static",
)
app.include_router(projects.router)
app.include_router(stories.router)
app.include_router(tasks.router)
app.include_router(jobs.router)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard(request: Request, db: DbSession) -> HTMLResponse:
    """Render the project dashboard with current totals and recent activity."""
    context = {
        "request": request,
        "project_count": db.query(func.count(Project.id)).scalar() or 0,
        "story_count": db.query(func.count(UserStory.id)).scalar() or 0,
        "task_count": db.query(func.count(Task.id)).scalar() or 0,
        "recent_projects": (
            db.query(Project).order_by(Project.updated_at.desc()).limit(5).all()
        ),
        "recent_jobs": db.query(Job).order_by(Job.created_at.desc()).limit(5).all(),
    }
    return templates.TemplateResponse(request, "dashboard.html", context)
