from fastapi import FastAPI
from pydantic import BaseModel

from repository_inspector import RepositoryReport, inspect_repository


class RepositoryResponse(BaseModel):
    name: str
    description: str | None
    language: str | None
    stars: int
    url: str


app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/repositories/{owner}/{repo}", response_model=RepositoryResponse)
def get_repository_report(owner: str, repo: str) -> RepositoryReport:
    repository_id = f"{owner}/{repo}"
    return inspect_repository(repository_id)
