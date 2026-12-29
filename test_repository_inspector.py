from unittest.mock import Mock, patch

import httpx
import pytest

from github_config import GITHUB_API_HEADERS, REQUEST_TIMEOUT_SECONDS
from repository_inspector import (
    InvalidRepositoryIdError,
    RepositoryDataError,
    RepositoryNotFoundError,
    RepositoryRequestError,
    RepositoryTimeoutError,
    build_repository_report,
    build_repository_api_url,
    fetch_repository_metadata,
    inspect_repository,
    parse_repository_id,
)


def test_parse_repository_id_returns_owner_and_repo():
    result = parse_repository_id("octocat/Hello-World")
    assert result == ("octocat", "Hello-World")


def test_parse_repository_id_strips_surrounding_whitespace():
    result = parse_repository_id("  octocat/Hello-World  ")
    assert result == ("octocat", "Hello-World")


@pytest.mark.parametrize(
    "invalid_id",
    [
        "",
        "Hello-World",
        "/Hello-World",
        "octocat/",
        "one/two/three",
    ],
)
def test_parse_repository_id_rejects_invalid_identifiers(invalid_id):
    with pytest.raises(InvalidRepositoryIdError):
        parse_repository_id(invalid_id)


def test_build_repository_api_url():
    result = build_repository_api_url("octocat/Hello-World")

    assert result == "https://api.github.com/repos/octocat/Hello-World"


def test_fetch_repository_metadata_returns_decoded_json():
    expected_data = {
        "full_name": "octocat/Hello-World",
        "html_url": "https://github.com/octocat/Hello-World",
    }

    fake_response = Mock()
    fake_response.json.return_value = expected_data

    with patch(
        "repository_inspector.httpx.get",
        return_value=fake_response,
    ) as mock_get:
        result = fetch_repository_metadata("octocat/Hello-World")

    mock_get.assert_called_once_with(
        "https://api.github.com/repos/octocat/Hello-World",
        headers=GITHUB_API_HEADERS,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    fake_response.raise_for_status.assert_called_once_with()
    assert result == expected_data


def test_fetch_repository_metadata_raises_for_not_found():
    url = "https://api.github.com/repos/octocat/missing-repository"

    fake_response = httpx.Response(
        status_code=404,
        request=httpx.Request("GET", url),
    )

    with patch(
        "repository_inspector.httpx.get",
        return_value=fake_response,
    ):
        with pytest.raises(RepositoryNotFoundError, match="not found") as error:
            fetch_repository_metadata("octocat/missing-repository")

    assert isinstance(error.value.__cause__, httpx.HTTPStatusError)


def test_fetch_repository_metadata_raises_for_timeout():
    url = "https://api.github.com/repos/octocat/Hello-World"

    timeout_error = httpx.ReadTimeout(
        "The read operation timed out",
        request=httpx.Request("GET", url),
    )

    with patch(
        "repository_inspector.httpx.get",
        side_effect=timeout_error,
    ):
        with pytest.raises(RepositoryTimeoutError, match="timed out") as error:
            fetch_repository_metadata("octocat/Hello-World")

    assert error.value.__cause__ is timeout_error


def test_fetch_repository_metadata_translates_server_error():
    url = "https://api.github.com/repos/octocat/Hello-World"
    fake_response = httpx.Response(
        status_code=500,
        request=httpx.Request("GET", url),
    )

    with patch(
        "repository_inspector.httpx.get",
        return_value=fake_response,
    ):
        with pytest.raises(RepositoryRequestError, match="status 500"):
            fetch_repository_metadata("octocat/Hello-World")


def test_fetch_repository_metadata_translates_connection_error():
    url = "https://api.github.com/repos/octocat/Hello-World"
    connection_error = httpx.ConnectError(
        "Connection failed",
        request=httpx.Request("GET", url),
    )

    with patch(
        "repository_inspector.httpx.get",
        side_effect=connection_error,
    ):
        with pytest.raises(RepositoryRequestError, match="Could not connect") as error:
            fetch_repository_metadata("octocat/Hello-World")

    assert error.value.__cause__ is connection_error


def test_fetch_repository_metadata_rejects_invalid_json():
    fake_response = Mock()
    json_error = ValueError("Invalid JSON")
    fake_response.json.side_effect = json_error

    with patch(
        "repository_inspector.httpx.get",
        return_value=fake_response,
    ):
        with pytest.raises(RepositoryDataError, match="invalid JSON") as error:
            fetch_repository_metadata("octocat/Hello-World")

    assert error.value.__cause__ is json_error


def test_fetch_repository_metadata_requires_json_object():
    fake_response = Mock()
    fake_response.json.return_value = ["unexpected", "list"]

    with patch(
        "repository_inspector.httpx.get",
        return_value=fake_response,
    ):
        with pytest.raises(RepositoryDataError, match="JSON object"):
            fetch_repository_metadata("octocat/Hello-World")


def test_build_repository_report_selects_expected_fields():
    metadata = {
        "name": "Hello-World",
        "description": "A sample repository",
        "language": "Python",
        "stargazers_count": 42,
        "html_url": "https://github.com/octocat/Hello-World",
        "ignored_github_field": "not part of our report",
    }

    report = build_repository_report(metadata)

    assert report == {
        "name": "Hello-World",
        "description": "A sample repository",
        "language": "Python",
        "stars": 42,
        "url": "https://github.com/octocat/Hello-World",
    }


def test_build_repository_report_allows_missing_optional_fields():
    metadata = {
        "name": "Hello-World",
        "stargazers_count": 42,
        "html_url": "https://github.com/octocat/Hello-World",
    }

    report = build_repository_report(metadata)

    assert report["description"] is None
    assert report["language"] is None


@pytest.mark.parametrize(
    "missing_field",
    ["name", "stargazers_count", "html_url"],
)
def test_build_repository_report_rejects_missing_required_fields(missing_field):
    metadata = {
        "name": "Hello-World",
        "description": None,
        "language": None,
        "stargazers_count": 42,
        "html_url": "https://github.com/octocat/Hello-World",
    }
    metadata.pop(missing_field)

    with pytest.raises(RepositoryDataError, match=missing_field):
        build_repository_report(metadata)


def test_inspect_repository_coordinates_fetch_and_report_building():
    metadata = {
        "name": "Hello-World",
        "description": "A sample repository",
        "language": "Python",
        "stargazers_count": 42,
        "html_url": "https://github.com/octocat/Hello-World",
    }

    with patch(
        "repository_inspector.fetch_repository_metadata",
        return_value=metadata,
    ) as mock_fetch:
        report = inspect_repository("octocat/Hello-World")

    mock_fetch.assert_called_once_with("octocat/Hello-World")
    assert report["name"] == "Hello-World"
    assert report["stars"] == 42
