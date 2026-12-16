"""CRUD routes for user stories."""

from typing import Annotated

from fastapi import APIRouter, Path, status

from app.models.project import Project
from app.models.user_story import UserStory
from app.routers.deps import DbSession, commit_or_400, get_or_404
from app.schemas.user_story import UserStoryCreate, UserStoryRead, UserStoryUpdate

router = APIRouter(tags=["user-stories"])

ProjectId = Annotated[int, Path(ge=1, description="Parent project primary key")]
StoryId = Annotated[int, Path(ge=1, description="User story primary key")]


@router.post(
    "/projects/{project_id}/stories",
    response_model=UserStoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user story",
    description="Creates a story under an existing project. A missing project returns 404.",
    responses={
        404: {"description": "Project not found"},
        422: {"description": "Title is missing, blank, or too long"},
    },
)
def create_story(project_id: ProjectId, payload: UserStoryCreate, db: DbSession) -> UserStory:
    get_or_404(db, Project, project_id, "Project")
    story = UserStory(project_id=project_id, title=payload.title, description=payload.description)
    return commit_or_400(db, story)


@router.get(
    "/projects/{project_id}/stories",
    response_model=list[UserStoryRead],
    summary="List stories in a project",
    description="Returns the user stories that belong to one project.",
    responses={404: {"description": "Project not found"}},
)
def list_project_stories(project_id: ProjectId, db: DbSession) -> list[UserStory]:
    get_or_404(db, Project, project_id, "Project")
    return db.query(UserStory).filter(UserStory.project_id == project_id).order_by(UserStory.id).all()


@router.get(
    "/stories",
    response_model=list[UserStoryRead],
    summary="List user stories",
    description="Returns every user story, oldest first.",
)
def list_stories(db: DbSession) -> list[UserStory]:
    return db.query(UserStory).order_by(UserStory.id).all()


@router.get(
    "/stories/{story_id}",
    response_model=UserStoryRead,
    summary="Get a user story",
    description="Returns one user story by id.",
    responses={404: {"description": "User story not found"}},
)
def get_story(story_id: StoryId, db: DbSession) -> UserStory:
    return get_or_404(db, UserStory, story_id, "User story")


@router.put(
    "/stories/{story_id}",
    response_model=UserStoryRead,
    summary="Update a user story",
    description="Replaces the title and description. A project_id moves the story only when that project exists.",
    responses={
        404: {"description": "User story or destination project not found"},
        422: {"description": "Title is missing, blank, or too long"},
    },
)
def update_story(story_id: StoryId, payload: UserStoryUpdate, db: DbSession) -> UserStory:
    story = get_or_404(db, UserStory, story_id, "User story")
    if payload.project_id is not None:
        get_or_404(db, Project, payload.project_id, "Project")
        story.project_id = payload.project_id
    story.title = payload.title
    story.description = payload.description
    return commit_or_400(db, story)


@router.delete(
    "/stories/{story_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a user story",
    description="Deletes the story. Database cascade also deletes its tasks.",
    responses={404: {"description": "User story not found"}},
)
def delete_story(story_id: StoryId, db: DbSession) -> None:
    story = get_or_404(db, UserStory, story_id, "User story")
    db.delete(story)
    db.commit()
