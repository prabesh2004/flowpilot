from fastapi import FastAPI

from repository_routes import router as repository_router


app = FastAPI()
app.include_router(repository_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
