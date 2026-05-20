from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_cache_service, get_current_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.task import TaskCreate, TaskPublic, TaskUpdate
from app.services.cache import CacheService
from app.services.task_service import create_task, delete_task, get_task_for_user, list_tasks_for_user, update_task

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("", response_model=list[TaskPublic])
def list_tasks(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    cache: Annotated[CacheService, Depends(get_cache_service)],
) -> list[TaskPublic]:
    cached_tasks = cache.get_task_list(current_user.id, current_user.role == UserRole.ADMIN)
    if cached_tasks is not None:
        return [TaskPublic.model_validate(task) for task in cached_tasks]

    tasks = [TaskPublic.model_validate(task) for task in list_tasks_for_user(db, current_user)]
    cache.set_task_list(current_user.id, current_user.role == UserRole.ADMIN, tasks)
    return tasks


@router.get("/{task_id}", response_model=TaskPublic)
def get_task(
    task_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TaskPublic:
    task = get_task_for_user(db, task_id, current_user)
    return TaskPublic.model_validate(task)


@router.post("", response_model=TaskPublic, status_code=status.HTTP_201_CREATED)
def create_task_endpoint(
    payload: TaskCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    cache: Annotated[CacheService, Depends(get_cache_service)],
) -> TaskPublic:
    task = create_task(db, payload, current_user)
    cache.invalidate_task_lists(current_user.id)
    return TaskPublic.model_validate(task)


@router.put("/{task_id}", response_model=TaskPublic)
def update_task_endpoint(
    task_id: int,
    payload: TaskUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    cache: Annotated[CacheService, Depends(get_cache_service)],
) -> TaskPublic:
    task = get_task_for_user(db, task_id, current_user)
    updated_task = update_task(db, task, payload)
    cache.invalidate_task_lists(updated_task.owner_id)
    return TaskPublic.model_validate(updated_task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_endpoint(
    task_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    cache: Annotated[CacheService, Depends(get_cache_service)],
) -> None:
    task = get_task_for_user(db, task_id, current_user)
    delete_task(db, task)
    cache.invalidate_task_lists(task.owner_id)

