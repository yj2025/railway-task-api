
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from sqlalchemy.exc import (
    IntegrityError,
    OperationalError,
    SQLAlchemyError,
    TimeoutError as SQLAlchemyTimeoutError,
)


logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(
        request: Request,
        exc: IntegrityError,
    ):
        logger.warning(
            "Database integrity violation: %s",
            type(exc).__name__,
        )

        return JSONResponse(
            status_code=409,
            content={
                "detail": "Database constraint violation"
            },
        )

    @app.exception_handler(OperationalError)
    @app.exception_handler(SQLAlchemyTimeoutError)
    async def database_unavailable_handler(
        request: Request,
        exc: SQLAlchemyError,
    ):
        logger.error(
            "Database unavailable: %s",
            type(exc).__name__,
        )

        return JSONResponse(
            status_code=503,
            content={
                "detail": "Database temporarily unavailable"
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(
        request: Request,
        exc: SQLAlchemyError,
    ):
        logger.error(
            "Unexpected database error: %s",
            type(exc).__name__,
        )

        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal database error"
            },
        )
