from fastapi import FastAPI

from app.config import (
    APP_NAME,
    APP_ENV,
    APP_VERSION,
    APP_DEBUG,
)

app = FastAPI(
    title=APP_NAME,
    description="Railway Hands-on Lab",
    version=APP_VERSION,
    debug=APP_DEBUG,
)

@app.get("/")
def root():
    return {
        "message": "Hello Railway",
        "service": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
    }

@app.get("/health")
def health_check():
    return {"status": "ok"}