"""CRUD routes for projects."""

from typing import Annotated

from fastapi import APIRouter, Path, status

from app.models.project import Project
from app.routers.deps import DbSession, commit_or_400, get_or_404
from app.schemas.project import ProjectCreate, ProjectRead

router = APIRouter(prefix="/projects", tags=["projects"])

ProjectId = Annotated[int, Path(ge=1, description="Project primary key")]


@router.post(
    "",
    response_model=ProjectRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
    description="Creates a project. The name is required and cannot be blank.",
    responses={422: {"description": "Name is missing, blank, or too long"}},
)
def create_project(payload: ProjectCreate, db: DbSession) -> Project:
    project = Project(name=payload.name, description=payload.description)
    return commit_or_400(db, project)


@router.get(
    "",
    response_model=list[ProjectRead],
    summary="List projects",
    description="Returns every project, oldest first.",
)
def list_projects(db: DbSession) -> list[Project]:
    return db.query(Project).order_by(Project.id).all()


@router.get(
    "/{project_id}",
    response_model=ProjectRead,
    summary="Get a project",
    description="Returns one project by id.",
    responses={404: {"description": "Project not found"}},
)
def get_project(project_id: ProjectId, db: DbSession) -> Project:
    return get_or_404(db, Project, project_id, "Project")


@router.put(
    "/{project_id}",
    response_model=ProjectRead,
    summary="Update a project",
    description="Replaces the project name and description. Omitted description clears it.",
    responses={
        404: {"description": "Project not found"},
        422: {"description": "Name is missing, blank, or too long"},
    },
)
def update_project(project_id: ProjectId, payload: ProjectCreate, db: DbSession) -> Project:
    project = get_or_404(db, Project, project_id, "Project")
    project.name = payload.name
    project.description = payload.description
    return commit_or_400(db, project)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project",
    description="Deletes the project. Database cascade also deletes its user stories and tasks.",
    responses={404: {"description": "Project not found"}},
)
def delete_project(project_id: ProjectId, db: DbSession) -> None:
    project = get_or_404(db, Project, project_id, "Project")
    db.delete(project)
    db.commit()
