import logging
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api_models import RepositoryResponse
from github_config import GITHUB_API_HEADERS, REQUEST_TIMEOUT_SECONDS
from main import app
from repository_inspector import (
    RepositoryDataError,
    RepositoryNotFoundError,
    RepositoryRequestError,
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

    with patch(
        "repository_routes.run_repository_workflow", return_value=expected_report
    ) as mock_workflow:
        response = client.get("/repositories/octocat/Hello-World")

    assert response.status_code == 200
    assert response.json() == expected_report
    mock_workflow.assert_called_once_with("octocat/Hello-World")


def test_repository_endpoint_builds_report_from_github_metadata():
    github_url = "https://api.github.com/repos/octocat/Hello-World"
    github_response = httpx.Response(
        status_code=200,
        request=httpx.Request("GET", github_url),
        json={
            "name": "Hello-World",
            "description": None,
            "language": "Python",
            "stargazers_count": 42,
            "html_url": "https://github.com/octocat/Hello-World",
            "full_name": "octocat/Hello-World",
        },
    )

    with patch("repository_inspector.httpx.get", return_value=github_response) as mock_get:
        response = client.get("/repositories/octocat/Hello-World")

    mock_get.assert_called_once_with(
        github_url,
        headers=GITHUB_API_HEADERS,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    assert response.status_code == 200
    assert response.json() == {
        "name": "Hello-World",
        "description": None,
        "language": "Python",
        "stars": 42,
        "url": "https://github.com/octocat/Hello-World",
    }


def test_repository_endpoint_returns_404_for_missing_repository():
    with patch(
        "repository_routes.run_repository_workflow",
        side_effect=RepositoryNotFoundError,
    ):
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


@pytest.mark.parametrize("error_type", [RepositoryRequestError, RepositoryDataError])
def test_repository_endpoint_logs_warning_and_returns_502(error_type, caplog):
    with patch("repository_routes.run_repository_workflow", side_effect=error_type):
        response = client.get("/repositories/octocat/Hello-World")

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Could not retrieve repository metadata from GitHub.",
    }
    assert (
        "repository_routes",
        logging.WARNING,
        f"GitHub repository inspection failed: {error_type.__name__}",
    ) in caplog.record_tuples


def test_repository_endpoint_logs_warning_and_returns_504_when_github_times_out(caplog):
    caplog.set_level(logging.INFO, logger="repository_workflow")
    github_url = "https://api.github.com/repos/octocat/Hello-World"
    timeout_error = httpx.ReadTimeout(
        "Simulated GitHub timeout",
        request=httpx.Request("GET", github_url),
    )

    with patch(
        "repository_inspector.httpx.get",
        side_effect=timeout_error,
    ) as mock_get:
        response = client.get("/repositories/octocat/Hello-World")

    mock_get.assert_called_once_with(
        github_url,
        headers=GITHUB_API_HEADERS,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    assert response.status_code == 504
    assert response.json() == {"detail": "GitHub did not respond in time."}
    assert (
        "repository_routes",
        logging.WARNING,
        "GitHub repository request timed out",
    ) in caplog.record_tuples
    assert (
        "repository_workflow",
        logging.INFO,
        "Repository report built",
    ) not in caplog.record_tuples


def test_repository_endpoint_documents_error_responses():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    responses = schema["paths"]["/repositories/{owner}/{repo}"]["get"]["responses"]
    for status in ("400", "404", "502", "504"):
        error_schema = responses[status]["content"]["application/json"]["schema"]
        assert error_schema["$ref"] == "#/components/schemas/ErrorResponse"

    error_model = schema["components"]["schemas"]["ErrorResponse"]
    assert "detail" in error_model["required"]
    assert error_model["properties"]["detail"]["type"] == "string"
