from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import RepositoryResponse, app
from repository_inspector import (
    RepositoryDataError,
    RepositoryNotFoundError,
    RepositoryRequestError,
    RepositoryTimeoutError,
)


client = TestClient(app)


def test_repository_response_accepts_valid_data():
    report_data = {
        "name": "repo-name",
        "description": None,
        "language": None,
        "stars": 42,
        "url": "https://example.com",
    }
    repo = RepositoryResponse(**report_data)
    repo_dict = repo.model_dump()
    assert repo_dict == report_data


def test_repository_response_rejects_invalid_stars():
    invalid_data = {
        "name": "repo-name",
        "description": None,
        "language": None,
        "stars": "many",
        "url": "https://example.com",
    }
    with pytest.raises(ValidationError):
        RepositoryResponse(**invalid_data)


def test_health_returns_ok():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_repository_endpoint_returns_report():
    expected_report = {
        "name": "Hello-World",
        "description": "My first repository on GitHub!",
        "language": None,
        "stars": 42,
        "url": "https://github.com/octocat/Hello-World",
    }

    with patch("main.inspect_repository", return_value=expected_report) as mock_inspect:
        response = client.get("/repositories/octocat/Hello-World")

    assert response.status_code == 200
    assert response.json() == expected_report
    mock_inspect.assert_called_once_with("octocat/Hello-World")


def test_repository_endpoint_returns_404_for_missing_repository():
    with patch("main.inspect_repository", side_effect=RepositoryNotFoundError):
        response = client.get("/repositories/octocat/missing-repository")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Public repository not found or not accessible.",
    }


def test_repository_endpoint_rejects_blank_owner_before_contacting_github():
    with patch("repository_inspector.httpx.get") as mock_get:
        response = client.get("/repositories/%20/Hello-World")

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Invalid repository identifier. Expected format: 'owner/repo'.",
    }
    mock_get.assert_not_called()


@pytest.mark.parametrize("error", [RepositoryRequestError, RepositoryDataError])
def test_repository_endpoint_returns_502_when_github_metadata_is_unavailable(error):
    with patch("main.inspect_repository", side_effect=error):
        response = client.get("/repositories/octocat/Hello-World")

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Could not retrieve repository metadata from GitHub.",
    }


def test_repository_endpoint_returns_504_when_github_times_out():
    with patch("main.inspect_repository", side_effect=RepositoryTimeoutError):
        response = client.get("/repositories/octocat/Hello-World")

    assert response.status_code == 504
    assert response.json() == {"detail": "GitHub did not respond in time."}
