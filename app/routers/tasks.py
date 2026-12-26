from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import (
    TaskCreate,
    TaskPage,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)
from app.security import require_api_key

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
    dependencies=[Depends(require_api_key)],
)

DbSession = Annotated[Session, Depends(get_db)]
TaskId = Annotated[int, Path(ge=1)]


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    data: TaskCreate,
    db: DbSession,
):
    return crud.create_task(db, data)


@router.get("", response_model=TaskPage)
def get_tasks(
    db: DbSession,
    page: Annotated[int, Query(ge=1, le=100000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    status: TaskStatus | None = None,
    priority: Annotated[int | None, Query(ge=1, le=5)] = None,
    sort_by: Literal["id", "priority", "created_at", "updated_at"] = "id",
    sort_order: Literal["asc", "desc"] = "asc",
):
    items, total = crud.get_tasks(
        db,
        page=page,
        page_size=page_size,
        status=status,
        priority=priority,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return TaskPage(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: TaskId, db: DbSession):
    task = crud.get_task(db, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    return task



@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
)
def update_task(
    task_id: TaskId,
    data: TaskUpdate,
    db: DbSession,
):
    task = crud.get_task(db, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    return crud.update_task(db, task, data)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_task(task_id: TaskId, db: DbSession):
    task = crud.get_task(db, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    crud.delete_task(db, task)

    return Response(status_code=204)
