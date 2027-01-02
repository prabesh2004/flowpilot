from unittest.mock import Mock, patch

import httpx
import pytest

from github_config import GITHUB_API_HEADERS, REQUEST_TIMEOUT_SECONDS
from repository_inspector import inspect_repository
from tool_registry import TOOL_DESCRIPTIONS, TOOLS, run_tool, run_tool_with_inputs


def test_registry_contains_repository_inspector():
    assert TOOLS["inspect_repository"] is inspect_repository


def test_tool_descriptions_match_registered_tools():
    assert TOOL_DESCRIPTIONS.keys() == TOOLS.keys()


def test_inspector_schema_requires_only_a_repository_id_string():
    schema = TOOL_DESCRIPTIONS["inspect_repository"]["input_schema"]

    assert schema["type"] == "object"
    assert list(schema["properties"]) == ["repository_id"]
    assert schema["properties"]["repository_id"]["type"] == "string"
    assert schema["required"] == ["repository_id"]
    assert schema["additionalProperties"] is False


def test_run_tool_passes_repository_id_and_returns_report():
    expected_report = {
        "name": "Hello-World",
        "description": None,
        "language": None,
        "stars": 42,
        "url": "https://github.com/octocat/Hello-World",
    }
    fake_inspector = Mock(return_value=expected_report)

    with patch.dict(TOOLS, {"inspect_repository": fake_inspector}):
        report = run_tool("inspect_repository", "octocat/Hello-World")

    fake_inspector.assert_called_once_with("octocat/Hello-World")
    assert report == expected_report


def test_run_tool_rejects_unknown_name_without_calling_inspector():
    fake_inspector = Mock()

    with patch.dict(TOOLS, {"inspect_repository": fake_inspector}):
        with pytest.raises(ValueError, match="Unknown tool: 'unknown_tool'"):
            run_tool("unknown_tool", "octocat/Hello-World")

    fake_inspector.assert_not_called()


def test_run_tool_with_inputs_passes_the_repository_id_to_the_runner():
    with patch("tool_registry.run_tool") as mock_run:
        result = run_tool_with_inputs(
            "inspect_repository", {"repository_id": "octocat/Hello-World"}
        )

    mock_run.assert_called_once_with("inspect_repository", "octocat/Hello-World")
    assert result is mock_run.return_value


def test_run_tool_with_inputs_builds_report_from_github_metadata():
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
        },
    )

    with patch("repository_inspector.httpx.get", return_value=github_response) as mock_get:
        report = run_tool_with_inputs(
            "inspect_repository", {"repository_id": "octocat/Hello-World"}
        )

    mock_get.assert_called_once_with(
        github_url,
        headers=GITHUB_API_HEADERS,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    assert report == {
        "name": "Hello-World",
        "description": None,
        "language": "Python",
        "stars": 42,
        "url": "https://github.com/octocat/Hello-World",
    }


@pytest.mark.parametrize(
    ("tool_name", "inputs", "message"),
    [
        ([], {"repository_id": "octocat/Hello-World"}, "Tool name must be a string"),
        ("inspect_repository", [], "Tool inputs must be an object"),
        ("inspect_repository", {}, "Tool inputs must contain only repository_id"),
        (
            "inspect_repository",
            {"repository_id": "octocat/Hello-World", "extra": True},
            "Tool inputs must contain only repository_id",
        ),
        ("inspect_repository", {"repository_id": 42}, "repository_id must be a string"),
    ],
)
def test_run_tool_with_inputs_rejects_invalid_values_before_running(
    tool_name, inputs, message
):
    with patch("tool_registry.run_tool") as mock_run:
        with pytest.raises(ValueError, match=message):
            run_tool_with_inputs(tool_name, inputs)

    mock_run.assert_not_called()
