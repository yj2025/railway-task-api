
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Task
from app.schemas import TaskCreate, TaskStatus, TaskUpdate


def create_task(
    db: Session,
    data: TaskCreate,
) -> Task:
    task = Task(**data.model_dump())

    db.add(task)
    db.commit()
    db.refresh(task)

    return task


def get_tasks(
    db: Session,
    *,
    page: int,
    page_size: int,
    status: TaskStatus | None,
    priority: int | None,
    sort_by: str,
    sort_order: str,
) -> tuple[list[Task], int]:
    conditions = []
    if status is not None:
        conditions.append(Task.status == status)
    if priority is not None:
        conditions.append(Task.priority == priority)

    columns = {
        "id": Task.id,
        "priority": Task.priority,
        "created_at": Task.created_at,
        "updated_at": Task.updated_at,
    }
    column = columns[sort_by]
    ordering = [column.desc() if sort_order == "desc" else column.asc()]
    if sort_by != "id":
        ordering.append(Task.id.asc())

    total = db.scalar(
        select(func.count()).select_from(Task).where(*conditions)
    ) or 0
    statement = (
        select(Task)
        .where(*conditions)
        .order_by(*ordering)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total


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
