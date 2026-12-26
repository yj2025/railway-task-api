
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Task
from app.schemas import TaskCreate, TaskUpdate


def create_task(
    db: Session,
    data: TaskCreate,
) -> Task:
    task = Task(**data.model_dump())

    db.add(task)
    db.commit()
    db.refresh(task)

    return task

def get_tasks(db: Session) -> list[Task]:
    statement = select(Task).order_by(Task.id)

    return list(db.scalars(statement).all())


def get_task(
    db: Session,
    task_id: int,
) -> Task | None:
    return db.get(Task, task_id)


def update_task(
    db: Session,
    task: Task,
    data: TaskUpdate,
) -> Task:
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    return task

def delete_task(
    db: Session,
    task: Task,
) -> None:
    db.delete(task)
    db.commit()
