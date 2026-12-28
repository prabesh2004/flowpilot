from pydantic import BaseModel


class RepositoryResponse(BaseModel):
    name: str
    description: str | None
    language: str | None
    stars: int
    url: str


class ErrorResponse(BaseModel):
    detail: str
