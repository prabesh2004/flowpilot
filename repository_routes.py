import logging

from fastapi import APIRouter, HTTPException

from api_models import ErrorResponse, RepositoryResponse
from repository_inspector import (
    InvalidRepositoryIdError,
    RepositoryDataError,
    RepositoryNotFoundError,
    RepositoryReport,
    RepositoryRequestError,
    RepositoryTimeoutError,
)
from repository_workflow import run_repository_workflow


logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
    "/repositories/{owner}/{repo}",
    response_model=RepositoryResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid repository identifier."},
        404: {
            "model": ErrorResponse,
            "description": "Repository missing or inaccessible.",
        },
        502: {
            "model": ErrorResponse,
            "description": "GitHub metadata could not be retrieved or used.",
        },
        504: {"model": ErrorResponse, "description": "The GitHub request timed out."},
    },
)
def get_repository_report(owner: str, repo: str) -> RepositoryReport:
    repository_id = f"{owner}/{repo}"
    try:
        return run_repository_workflow(repository_id)
    except InvalidRepositoryIdError as error:
        raise HTTPException(
            status_code=400,
            detail="Invalid repository identifier. Expected format: 'owner/repo'.",
        ) from error
    except RepositoryNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail="Public repository not found or not accessible.",
        ) from error
    except RepositoryTimeoutError as error:
        logger.warning("GitHub repository request timed out")
        raise HTTPException(
            status_code=504,
            detail="GitHub did not respond in time.",
        ) from error
    except (RepositoryRequestError, RepositoryDataError) as error:
        logger.warning(f"GitHub repository inspection failed: {type(error).__name__}")
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve repository metadata from GitHub.",
        ) from error
