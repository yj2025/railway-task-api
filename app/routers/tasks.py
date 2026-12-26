from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import (
    TaskCreate,
    TaskResponse,
    TaskUpdate,
)

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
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


@router.get("", response_model=list[TaskResponse])
def get_tasks(db: DbSession):
    return crud.get_tasks(db)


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
