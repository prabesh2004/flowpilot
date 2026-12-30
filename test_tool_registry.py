from unittest.mock import Mock, patch

import pytest

from repository_inspector import inspect_repository
from tool_registry import TOOLS, run_tool


def test_registry_contains_repository_inspector():
    assert TOOLS["inspect_repository"] is inspect_repository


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
