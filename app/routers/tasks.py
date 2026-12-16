"""CRUD routes for tasks."""

from typing import Annotated

from fastapi import APIRouter, Path, status

from app.models.task import Task
from app.models.user_story import UserStory
from app.routers.deps import DbSession, commit_or_400, get_or_404
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(tags=["tasks"])

StoryId = Annotated[int, Path(ge=1, description="Parent user story primary key")]
TaskId = Annotated[int, Path(ge=1, description="Task primary key")]


@router.post(
    "/stories/{story_id}/tasks",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task",
    description="Creates a task under an existing user story. A missing story returns 404.",
    responses={
        404: {"description": "User story not found"},
        422: {"description": "Title is missing, blank, or too long"},
    },
)
def create_task(story_id: StoryId, payload: TaskCreate, db: DbSession) -> Task:
    get_or_404(db, UserStory, story_id, "User story")
    task = Task(user_story_id=story_id, title=payload.title, description=payload.description)
    return commit_or_400(db, task)


@router.get(
    "/stories/{story_id}/tasks",
    response_model=list[TaskRead],
    summary="List tasks in a story",
    description="Returns the tasks that belong to one user story.",
    responses={404: {"description": "User story not found"}},
)
def list_story_tasks(story_id: StoryId, db: DbSession) -> list[Task]:
    get_or_404(db, UserStory, story_id, "User story")
    return db.query(Task).filter(Task.user_story_id == story_id).order_by(Task.id).all()


@router.get(
    "/tasks",
    response_model=list[TaskRead],
    summary="List tasks",
    description="Returns every task, oldest first.",
)
def list_tasks(db: DbSession) -> list[Task]:
    return db.query(Task).order_by(Task.id).all()


@router.get(
    "/tasks/{task_id}",
    response_model=TaskRead,
    summary="Get a task",
    description="Returns one task by id.",
    responses={404: {"description": "Task not found"}},
)
def get_task(task_id: TaskId, db: DbSession) -> Task:
    return get_or_404(db, Task, task_id, "Task")


@router.put(
    "/tasks/{task_id}",
    response_model=TaskRead,
    summary="Update a task",
    description="Replaces the title and description. A user_story_id moves the task only when that story exists.",
    responses={
        404: {"description": "Task or destination user story not found"},
        422: {"description": "Title is missing, blank, or too long"},
    },
)
def update_task(task_id: TaskId, payload: TaskUpdate, db: DbSession) -> Task:
    task = get_or_404(db, Task, task_id, "Task")
    if payload.user_story_id is not None:
        get_or_404(db, UserStory, payload.user_story_id, "User story")
        task.user_story_id = payload.user_story_id
    task.title = payload.title
    task.description = payload.description
    return commit_or_400(db, task)


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
    description="Deletes one task.",
    responses={404: {"description": "Task not found"}},
)
def delete_task(task_id: TaskId, db: DbSession) -> None:
    task = get_or_404(db, Task, task_id, "Task")
    db.delete(task)
    db.commit()
