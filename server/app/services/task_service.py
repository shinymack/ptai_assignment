import logging

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.task import Task
from app.models.user import User, UserRole
from app.schemas.task import TaskCreate, TaskUpdate

logger = logging.getLogger("primetrade")


def list_tasks_for_user(db: Session, current_user: User) -> list[Task]:
    query = select(Task).order_by(Task.updated_at.desc())
    if current_user.role != UserRole.ADMIN:
        query = query.where(Task.owner_id == current_user.id)
    return list(db.scalars(query))


def get_task_for_user(db: Session, task_id: int, current_user: User) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise AppError(status.HTTP_404_NOT_FOUND, "Task not found.")
    if current_user.role != UserRole.ADMIN and task.owner_id != current_user.id:
        raise AppError(status.HTTP_403_FORBIDDEN, "You do not have access to this task.")
    return task


def create_task(db: Session, payload: TaskCreate, current_user: User) -> Task:
    task = Task(**payload.model_dump(), owner_id=current_user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    logger.info("task_created", extra={"extra_data": {"task_id": task.id, "owner_id": current_user.id}})
    return task


def update_task(db: Session, task: Task, payload: TaskUpdate) -> Task:
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(task, field, value)
    db.add(task)
    db.commit()
    db.refresh(task)
    logger.info("task_updated", extra={"extra_data": {"task_id": task.id, "owner_id": task.owner_id}})
    return task


def delete_task(db: Session, task: Task) -> None:
    logger.info("task_deleted", extra={"extra_data": {"task_id": task.id, "owner_id": task.owner_id}})
    db.delete(task)
    db.commit()

