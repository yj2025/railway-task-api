from fastapi import FastAPI

app = FastAPI(
    title="Railway Task API",
    description="Railway Hands-on Lab",
    version="0.1.0",
)

@app.get("/")
def root():
    return {
        "message": "Hello Railway",
        "service": "railway-task-api",
        "version": "0.1.0",
    }

@app.get("/health")
def health_check():
    return {"status": "ok"}