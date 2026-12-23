from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import RepositoryResponse, app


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
