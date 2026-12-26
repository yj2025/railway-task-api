# Temporary comment to exercise Railway's /app/** watch path.
import logging
from app.exceptions import register_exception_handlers
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import APP_DEBUG, APP_ENV, APP_NAME, APP_VERSION, IS_DEVELOPMENT
from app.database import engine
from app.routers.tasks import router as tasks_router
from app.security import require_api_key

logger = logging.getLogger(__name__)

app = FastAPI(
    title=APP_NAME,
    description="Railway Hands-on Lab",
    version=APP_VERSION,
    debug=APP_DEBUG,
    openapi_url="/openapi.json" if IS_DEVELOPMENT else None,
    docs_url="/docs" if IS_DEVELOPMENT else None,
    redoc_url="/redoc" if IS_DEVELOPMENT else None,
)
app.include_router(tasks_router)
register_exception_handlers(app)

@app.get("/")
def root():
    return {
        "message": "Hello Railway",
        "service": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
        "release": "autodeploy-v2",
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/health/db", dependencies=[Depends(require_api_key)])
def database_health_check():
    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Database is not configured",
        )

    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar_one()

        return {
            "status": "ok",
            "database": "connected",
            "result": result,
        }
    except SQLAlchemyError as exc:
        logger.error("Database health check failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        ) from None
